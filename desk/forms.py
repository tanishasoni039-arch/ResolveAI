import re
from django import forms
from django.contrib.auth.models import User
from .models import Complaint, Feedback

class ReportForm(forms.Form):
    description = forms.CharField(min_length=12,max_length=4000,widget=forms.Textarea(attrs={"rows":6,"placeholder":"What happened, and where on campus?"}))
    def clean_description(self):
        value = self.cleaned_data["description"]
        if len(re.findall(r"[A-Za-z]+",value)) < 3:
            raise forms.ValidationError("Describe the issue in at least three English words.")
        return value

class TriageForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ["category","priority","department","status","sentiment_override","remarks"]
        widgets = {"remarks":forms.Textarea(attrs={"rows":3,"maxlength":2000})}

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["rating","comment"]
        widgets = {"comment":forms.Textarea(attrs={"rows":3,"maxlength":2000})}

class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name","last_name","email"]

