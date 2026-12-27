from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render,redirect
from .forms import ProfileForm

def register(request):
    form = UserCreationForm(request.POST if request.method=="POST" else None)
    if request.method=="POST" and form.is_valid():
        login(request,form.save())
        return redirect("dashboard")
    return render(request,"form.html",{"form":form,"title":"Create an account","action":"Create account"})

@login_required
def profile(request):
    form = ProfileForm(request.POST if request.method=="POST" else None,instance=request.user)
    if request.method=="POST" and form.is_valid():
        form.save()
        messages.success(request,"Profile updated.")
        return redirect("profile")
    return render(request,"form.html",{"form":form,"title":"My profile","action":"Save changes"})

