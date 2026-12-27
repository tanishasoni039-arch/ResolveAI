from django.contrib import messages
from django.contrib.auth.decorators import login_required
from datetime import date
from django.core.paginator import Paginator
from django.core import signing
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from .models import Complaint, ROUTES, STATUSES, PRIORITIES, SENTIMENTS, History, Feedback, Department
from .forms import ReportForm, TriageForm, FeedbackForm
from .services import review, submit

def visible(user):
    qs = Complaint.objects.select_related("department","owner","analysis")
    return qs if user.is_staff else qs.filter(owner=user)

def filtered(request):
    qs = visible(request.user)
    query = request.GET.get("q","").strip()
    if query:
        clause = Q(description__icontains=query)|Q(department__name__icontains=query)
        number = query.upper().removeprefix("CMP-")
        if number.isascii() and number.isdigit() and len(number)<19:
            clause |= Q(pk=int(number))
        qs = qs.filter(clause)
    for key in ["category","priority","status"]:
        if key == "priority" and request.GET.get(key) == "Urgent":
            qs = qs.filter(priority__in=["Critical","High"])
            continue
        if request.GET.get(key):
            qs = qs.filter(**{key:request.GET[key]})
    if department := request.GET.get("department"):
        qs = qs.filter(department__name=department)
    for key, lookup in [("start","created__date__gte"),("end","created__date__lte")]:
        try:
            bound = date.fromisoformat(request.GET.get(key,""))
        except ValueError:
            continue
        qs = qs.filter(**{lookup:bound})
    if request.GET.get("sort")=="Oldest":
        qs = qs.order_by("created","id")
    if sentiment := request.GET.get("sentiment"):
        qs = qs.filter(Q(sentiment_override=sentiment) | Q(sentiment_override="",analysis__sentiment=sentiment))
    if request.GET.get("duplicates")=="1" and request.user.is_staff:
        qs = qs.filter(analysis__duplicate__isnull=False)
    return qs

@login_required
def reports(request):
    filters = [(k,label,values,request.GET.get(k)) for k,label,values in [("category","Category",ROUTES),("priority","Priority",[*PRIORITIES,"Urgent"]),("status","Status",STATUSES),("sentiment","Sentiment",SENTIMENTS)]]
    filters.append(("department","Department",Department.objects.values_list("name",flat=True),request.GET.get("department")))
    page = Paginator(filtered(request),12).get_page(request.GET.get("page"))
    return render(request,"reports.html",{"reports":page,"filters":filters})

@login_required
def create(request):
    form = ReportForm(request.POST if request.method=="POST" else None)
    result = None
    token = ""
    if request.method=="POST" and form.is_valid():
        description = form.cleaned_data["description"]
        result = review(description)
        # Bind confirmation to this user, this text and the current duplicate warning.
        payload = [request.user.pk,description,result["duplicate_id"],result["similarity"]]
        try:
            confirmed = signing.loads(request.POST.get("token",""),salt="review",max_age=1800)==payload
        except signing.BadSignature:
            confirmed = False
        if confirmed and request.POST.get("action")=="submit":
            report = submit(request.user,description,result)
            messages.success(request,f"{report.ticket} submitted.")
            return redirect("detail",pk=report.pk)
        token = signing.dumps(payload,salt="review")
    return render(request,"create.html",{"form":form,"result":result,"department":ROUTES[result["category"]] if result else "","token":token})

@login_required
@transaction.atomic
def detail(request,pk):
    report = get_object_or_404(visible(request.user),pk=pk)
    triage = TriageForm(instance=report) if request.user.is_staff else None
    feedback = FeedbackForm() if report.owner_id==request.user.pk and report.status=="Resolved" and not hasattr(report,"feedback") else None
    if request.method=="POST":
        if request.POST.get("action")=="triage" and request.user.is_staff:
            triage = TriageForm(request.POST,instance=report)
            if triage.is_valid():
                triage.save()
                History.objects.create(complaint=report,actor=request.user,status=report.status,note=report.remarks or "Updated " + ", ".join(triage.changed_data))
                messages.success(request,"Complaint updated.")
                return redirect("detail",pk=pk)
        elif request.POST.get("action")=="feedback" and feedback is not None:
            feedback = FeedbackForm(request.POST)
            if feedback.is_valid():
                Feedback.objects.get_or_create(complaint=report,defaults=feedback.cleaned_data)
                messages.success(request,"Feedback recorded.")
                return redirect("detail",pk=pk)
        else:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
    return render(request,"detail.html",{"r":report,"triage":triage,"feedback_form":feedback})




