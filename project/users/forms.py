from urllib.parse import urlsplit
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()


class User_Registration_Form(forms.Form):
    STUDY_CHOICES = [
        ("DS", "Data Science"), ("NET", "Networking"), ("FRT_DEV", "Front-End Development"),
        ("BCK_DEV", "Back-End Development"), ("FS_DEV", "Full-Stack Development"),
        ("DE", "Data Engineering"), ("CYBER", "Cybersecurity"),
        ("CLOUD", "Cloud & DevOps"), ("RESEARCH", "Research"),
    ]
    LEVELS = [("BGR", "Beginner"), ("JNR", "Junior")]
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(max_length=150, widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    cellphone = forms.CharField(max_length=30, widget=forms.TextInput(attrs={"autocomplete": "tel", "type": "tel"}))
    study_path = forms.ChoiceField(choices=STUDY_CHOICES)
    level = forms.ChoiceField(choices=LEVELS)
    github_url = forms.URLField(max_length=200, label="GitHub profile URL")
    password1 = forms.CharField(max_length=128, strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(max_length=128, strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean_github_url(self):
        value = self.cleaned_data["github_url"]
        url = urlsplit(value)
        if url.scheme != "https" or url.netloc.lower() != "github.com" or len(url.path.strip("/").split("/")) != 1 or not url.path.strip("/") or url.query or url.fragment:
            raise ValidationError("Enter an HTTPS GitHub profile URL, such as https://github.com/username.")
        return value

    def clean(self):
        data = super().clean()
        password = data.get("password1")
        if password and data.get("password2") and password != data["password2"]:
            self.add_error("password2", "Passwords do not match.")
        if password:
            try:
                validate_password(password, User(username=data.get("email", ""), email=data.get("email", "")))
            except ValidationError as error:
                self.add_error("password1", error)
        return data


class Login_Form(forms.Form):
    # Username support preserves access for locally created superusers.
    email = forms.CharField(max_length=150, label="Email or username", widget=forms.TextInput(attrs={"autocomplete": "username"}))
    password = forms.CharField(max_length=128, strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
