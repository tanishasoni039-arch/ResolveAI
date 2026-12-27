import json
from io import StringIO
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, SimpleTestCase, TestCase
from .models import Complaint, Feedback
from .nlp import analyze, closest
from .services import review, submit

class LanguageTests(SimpleTestCase):
    def test_demonstration(self):
        example = json.loads((settings.BASE_DIR/"data/complaints.json").read_text())[0][0]
        result = analyze(example)
        self.assertEqual((result["category"],result["priority"],result["sentiment"]),("Electrical","Critical","Negative"))
        self.assertTrue({"burning smell","switchboard","laboratory","fire"}.issubset(result["keywords"]))

    def test_negation_and_safety(self):
        self.assertNotEqual(analyze("There is no fire in the office.")["priority"],"Critical")
        self.assertEqual(analyze("Thanks for attending to the exposed wire today!")["priority"],"Critical")
        self.assertIn("not",analyze("The internet is not working")["tokens"])

    def test_similarity(self):
        self.assertEqual(closest(["router"],[(8,["router"])]),(8,100))
        self.assertEqual(closest(["router"],[(8,["ceiling"])]),(None,0))
        self.assertEqual(closest([],[]),(None,0))

class PortalTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user("reader")
        self.staff = User.objects.create_user("operator",is_staff=True)
        self.client.force_login(self.student)
        self.description = "The wifi router in the library is not working."

    def report(self):
        return submit(self.student,self.description,review(self.description))

    def test_review_and_confirmation(self):
        url = "/complaints/new/"
        self.report()
        data = {"description":self.description}
        preview = self.client.post(url,data)
        self.assertContains(preview,"100.0%")
        self.assertContains(preview,"IT Services")
        self.assertEqual(Complaint.objects.count(),1)
        token = preview.context["token"]
        self.client.post(url,dict(data,action="submit",token="invalid"))
        self.assertEqual(Complaint.objects.count(),1)
        done = self.client.post(url,dict(data,action="submit",token=token),follow=True)
        self.assertContains(done,"CMP-0002")
        self.assertEqual(Complaint.objects.first().analysis.similarity,100)

    def test_private_views_and_csv(self):
        report = self.report()
        self.client.force_login(User.objects.create_user("another"))
        self.assertEqual(self.client.get(f"/complaints/{report.pk}/").status_code,404)
        self.assertNotContains(self.client.get("/complaints/"),self.description)
        self.assertNotContains(self.client.get("/dashboard/"),self.description)
        for url in ["/staff/users/","/staff/export/"]:
            self.assertEqual(self.client.get(url).status_code,403)

    def test_triage_and_feedback(self):
        report = self.report()
        url = f"/complaints/{report.pk}/"
        data = dict(action="triage",category="Academic",priority="Low",department=report.department_id,status="Resolved",remarks="Router repaired",sentiment_override="Positive")
        self.assertEqual(self.client.post(url,data).status_code,403)
        self.assertEqual(self.client.post(url,{"action":"feedback","rating":5}).status_code,403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.post(url,data,follow=True),"Router repaired")
        report.refresh_from_db()
        self.assertEqual(report.priority,"Low")
        self.assertEqual(report.analysis.priority,"High")
        self.assertEqual(report.history.count(),2)
        self.assertEqual(report.sentiment,"Positive")
        self.assertNotEqual(report.analysis.sentiment,report.sentiment)
        self.assertContains(self.client.get("/complaints/?sentiment=Positive"),report.ticket)
        self.assertContains(self.client.get("/staff/export/?priority=Low"),report.ticket)
        self.assertNotContains(self.client.get("/staff/export/?priority=Critical"),report.ticket)
        self.client.force_login(self.student)
        self.client.post(url,dict(action="feedback",rating=5,comment="Fixed"))
        self.assertEqual(Feedback.objects.get().rating,5)

    def test_registration_profile_and_access(self):
        self.client.logout()
        self.assertEqual(self.client.get("/dashboard/").status_code,302)
        data = dict(username="new.student",password1="CampusRain747!",password2="CampusRain747!")
        self.assertContains(self.client.post("/register/",data,follow=True),"Workspace overview")
        self.client.post("/profile/",dict(first_name="Lea",last_name="",email="lea@example.org"))
        self.assertContains(self.client.get("/profile/"),"Lea")
        self.client.post("/logout/")
        self.assertContains(self.client.post("/login/",dict(username="new.student",password=data["password1"]),follow=True),"Lea")
        self.client.force_login(self.staff)
        self.client.post("/staff/users/",dict(member=self.student.pk,active="no"))
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_active)

    def test_seed_and_metrics(self):
        for _ in range(2):
            call_command("seed_demo",stdout=StringIO())
        self.client.force_login(self.staff)
        dashboard = self.client.get("/dashboard/")
        self.assertEqual(dashboard.context["stats"]["Total complaints"],12)
        self.assertEqual(dashboard.context["stats"]["Resolved"],3)
        self.assertContains(self.client.get("/complaints/?duplicates=1"),"CMP-0009")

    def test_validation_and_csrf(self):
        self.assertContains(self.client.post("/complaints/new/",{"description":"!"}),"at least")
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.student)
        self.assertEqual(protected.post("/complaints/new/",{"description":self.description}).status_code,403)



    def test_public_playground_keeps_reports_private(self):
        self.report()
        self.client.logout()
        self.assertContains(self.client.get("/"),"Every voice,")
        data = {"description":self.description}
        preview = self.client.post("/playground/",data).json()
        self.assertEqual(preview["department"],"IT Services")
        self.assertEqual(preview["similarity"],0)
        self.client.force_login(self.student)
        self.assertEqual(self.client.post("/playground/",data).json()["similarity"],100)
        self.assertEqual(Complaint.objects.count(),1)
        self.assertEqual(self.client.post("/playground/",{"description":"!"}).status_code,400)

    def test_catalog_analytics_and_departments(self):
        report = self.report()
        self.assertContains(self.client.get("/analytics/"),"Complaint analytics")
        self.assertNotContains(self.client.get("/complaints/?department=Facilities"),report.ticket)
        self.assertContains(self.client.get("/complaints/?department=IT+Services"),report.ticket)
        self.assertEqual(self.client.post("/staff/departments/",{"name":"Library"}).status_code,403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.post("/staff/departments/",{"name":"Library"},follow=True),"Library")
