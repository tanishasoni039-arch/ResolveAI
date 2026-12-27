from collections import Counter,defaultdict
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from .views import visible
from .models import History
from django.db.models import Min

@login_required
def home(request):
    rows = list(visible(request.user))
    statuses = Counter(r.status for r in rows)
    resolved = statuses["Resolved"]
    stats = {"Total complaints":len(rows),"Pending":statuses["Pending"],"Resolved":resolved,"High & critical":sum(r.priority in ("High","Critical") for r in rows),"Resolution rate":f"{resolved/len(rows):.0%}" if rows else "0%"}
    stats["Active complaints"] = sum(statuses[s] for s in ("Pending","Assigned","In Progress"))
    events = History.objects.filter(complaint__in=visible(request.user))
    firsts = events.filter(status="Resolved").values("complaint_id","complaint__created").annotate(first=Min("created"))
    hours = [(v["first"]-v["complaint__created"]).total_seconds()/3600 for v in firsts]
    average = f"{sum(hours)/len(hours):.1f} hours" if hours else "No resolutions yet"
    months = Counter(timezone.localtime(r.created).strftime("%Y-%m") for r in rows)
    problems = Counter()
    departments = defaultdict(lambda:[0,0])
    for r in rows:
        problems.update(set(r.analysis.keywords))
        counts = departments[r.department.name]
        counts[0] += 1
        counts[1] += int(r.status=="Resolved")
    charts = [("Monthly volume","line",dict(sorted(months.items()))),("By category","bar",dict(Counter(r.category for r in rows))),("By sentiment","doughnut",dict(Counter(r.sentiment for r in rows))),("By priority","bar",dict(Counter(r.priority for r in rows)))]
    return render(request,"home.html",{"average":average,"events":events.select_related("complaint").order_by("-created")[:5],"analytics_page":request.resolver_match.url_name=="analytics","stats":stats,"charts":charts,"recent":rows[:5],"problems":problems.most_common(6),"departments":sorted(departments.items())})


