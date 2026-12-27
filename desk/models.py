from django.db import models
from django.contrib.auth.models import User

ROUTES = {"Infrastructure":"Facilities","Electrical":"Electrical Maintenance","Cleanliness":"Housekeeping","Academic":"Academic Affairs","Internet and IT":"IT Services","Administration":"Administration","Security":"Campus Security","Other":"Help Desk"}
PRIORITIES = ["Low","Medium","High","Critical"]
STATUSES = ["Pending","Assigned","In Progress","Resolved","Rejected"]
SENTIMENTS = ["Positive","Neutral","Negative"]

def choices(values):
    return [(v,v) for v in values]

class Department(models.Model):
    name = models.CharField(max_length=80, unique=True)
    def __str__(self):
        return self.name

class Complaint(models.Model):
    owner = models.ForeignKey(User,on_delete=models.CASCADE)
    description = models.TextField()
    category = models.CharField(max_length=32, choices=choices(ROUTES))
    priority = models.CharField(max_length=12, choices=choices(PRIORITIES))
    department = models.ForeignKey(Department,on_delete=models.PROTECT)
    status = models.CharField(max_length=16, choices=choices(STATUSES), default="Pending")
    sentiment_override = models.CharField(max_length=12, choices=choices(SENTIMENTS), blank=True)
    @property
    def sentiment(self):
        return self.sentiment_override or self.analysis.sentiment

    remarks = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created","-id"]
    @property
    def ticket(self):
        return f"CMP-{self.pk:04d}"

class Analysis(models.Model):
    complaint = models.OneToOneField(Complaint,on_delete=models.CASCADE,related_name="analysis")
    category = models.CharField(max_length=32)
    priority = models.CharField(max_length=12)
    sentiment = models.CharField(max_length=12, choices=choices(SENTIMENTS))
    score = models.FloatField()
    keywords = models.JSONField(default=list)
    tokens = models.JSONField(default=list)
    duplicate = models.ForeignKey(Complaint,null=True,on_delete=models.SET_NULL,related_name="similar_reports")
    similarity = models.FloatField(default=0)

class History(models.Model):
    complaint = models.ForeignKey(Complaint,on_delete=models.CASCADE,related_name="history")
    actor = models.ForeignKey(User,null=True,on_delete=models.SET_NULL)
    status = models.CharField(max_length=16)
    note = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

class Feedback(models.Model):
    complaint = models.OneToOneField(Complaint,on_delete=models.CASCADE,related_name="feedback")
    rating = models.PositiveSmallIntegerField(choices=[(n,str(n)) for n in range(1,6)])
    comment = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

