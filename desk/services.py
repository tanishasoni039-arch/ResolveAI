from django.db import transaction
from .models import Complaint, Analysis, History, Department, ROUTES
from .nlp import analyze, closest

def review(description):
    result = analyze(description)
    duplicate, percentage = closest(result["tokens"],Analysis.objects.values_list("complaint_id","tokens"))
    return dict(**result, duplicate_id=duplicate, similarity=percentage)

@transaction.atomic
def submit(owner, description, result):
    department,_ = Department.objects.get_or_create(name=ROUTES[result["category"]])
    report = Complaint.objects.create(owner=owner,description=description,category=result["category"],priority=result["priority"],department=department)
    Analysis.objects.create(complaint=report,**result)
    History.objects.create(complaint=report,actor=owner,status="Pending",note="Complaint received")
    return report
