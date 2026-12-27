from time import perf_counter
from django import forms
from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from .forms import ReportForm
from .models import Complaint, Department, ROUTES
from .nlp import analyze, closest
from .staff import staff_only
from .views import visible

def landing(request):
    totals = Complaint.objects.aggregate(total=Count("id"), resolved=Count("id",filter=Q(status="Resolved")))
    return render(request,"landing.html",{"totals":totals,"departments":Department.objects.count(),"routes":ROUTES})

@require_POST
def playground(request):
    started = perf_counter()
    form = ReportForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"error":" ".join(form.errors["description"])},status=400)
    title = request.POST.get("title","").strip()
    if len(title)>120:
        return JsonResponse({"error":"Use a title under 121 characters."},status=400)
    data = analyze((title+" "+form.cleaned_data["description"]).strip())
    records = visible(request.user).values_list("id","analysis__tokens") if request.user.is_authenticated else []
    _, similarity = closest(data.pop("tokens"),records)
    return JsonResponse(dict(**data,department=ROUTES[data["category"]],similarity=similarity,duration_ms=round((perf_counter()-started)*1000,1)))

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name"]

@staff_only
def departments(request):
    form = DepartmentForm(request.POST if request.method=="POST" else None)
    if request.method=="POST" and form.is_valid():
        form.save()
        messages.success(request,"Department added and available for assignment.")
        return redirect("departments")
    return render(request,"departments.html",{"form":form,"items":Department.objects.order_by("name")})
