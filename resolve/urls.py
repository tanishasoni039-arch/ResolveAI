from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from desk import accounts,analytics,staff,views,platform

urlpatterns = [
    path("",platform.landing,name="home"),
    path("dashboard/",analytics.home,name="dashboard"),
    path("analytics/",analytics.home,name="analytics"),
    path("playground/",platform.playground,name="playground"),
    path("staff/departments/",platform.departments,name="departments"),
    path("login/",LoginView.as_view(template_name="login.html"),name="login"),
    path("logout/",LogoutView.as_view(),name="logout"),
    path("register/",accounts.register,name="register"),
    path("profile/",accounts.profile,name="profile"),
    path("complaints/",views.reports,name="reports"),
    path("complaints/new/",views.create,name="create"),
    path("complaints/<int:pk>/",views.detail,name="detail"),
    path("staff/users/",staff.members,name="members"),
    path("staff/export/",staff.export,name="export"),
]

