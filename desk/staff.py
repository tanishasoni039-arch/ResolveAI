import csv
from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render, redirect
from .views import filtered

def staff_only(view):
    @login_required
    @wraps(view)
    def wrapped(request,*args,**kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request,*args,**kwargs)
    return wrapped

@staff_only
def members(request):
    if request.method=="POST":
        member = get_object_or_404(User,pk=request.POST.get("member") if request.POST.get("member","").isdigit() else 0,is_staff=False,is_superuser=False)
        member.is_active = request.POST.get("active")=="yes"
        member.save(update_fields=["is_active"])
        messages.success(request,"Account access updated.")
        return redirect("members")
    return render(request,"members.html",{"members":User.objects.order_by("username")})

@staff_only
def export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]='attachment; filename="resolveai-complaints.csv"'
    writer = csv.writer(response)
    writer.writerow(["ID","User","Description","Category","Priority","Department","Status","Sentiment","Score","Remarks","Created"])
    for r in filtered(request):
        cells = [r.ticket,r.owner.username,r.description,r.category,r.priority,r.department.name,r.status,r.sentiment,r.analysis.score,r.remarks,r.created.isoformat()]
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v for v in cells])
    return response

