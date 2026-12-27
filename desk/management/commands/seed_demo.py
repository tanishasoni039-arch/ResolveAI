import json
from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from desk.models import Complaint, History
from desk.services import submit, review

class Command(BaseCommand):
    help = "Load fictional campus complaints through the normal NLP pipeline."
    @transaction.atomic
    def handle(self,*args,**options):
        student,new = User.objects.get_or_create(username="demo.student")
        if new:
            student.set_unusable_password()
            student.save()
        elif student.has_usable_password() and not Complaint.objects.filter(owner=student).exists():
            raise CommandError("demo.student already belongs to an existing account.")
        rows = json.loads((settings.BASE_DIR/"data/complaints.json").read_text())
        added = 0
        for i,(description,status) in enumerate(rows):
            if Complaint.objects.filter(owner=student,description=description).exists():
                continue
            r = submit(student,description,review(description))
            created = timezone.now()-timedelta(days=(len(rows)-i)*7)
            Complaint.objects.filter(pk=r.pk).update(created=created,status=status)
            r.history.update(created=created)
            if status!="Pending":
                event = History.objects.create(complaint=r,status=status,note="Demo department update")
                History.objects.filter(pk=event.pk).update(created=created+timedelta(days=1))
            added += 1
        self.stdout.write(self.style.SUCCESS(f"Loaded {added} sample complaints."))
