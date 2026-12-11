from urllib.parse import urlsplit
import re
from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password, password_validators_help_text_html, get_default_password_validators, MinimumLengthValidator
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
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"autocomplete": "name", "enterkeyhint": "next", "placeholder": "Your full name"}))
    email = forms.EmailField(max_length=150, widget=forms.EmailInput(attrs={"autocomplete": "email", "autocapitalize": "none", "spellcheck": "false", "enterkeyhint": "next", "placeholder": "name@example.com"}))
    cellphone = forms.CharField(max_length=30, widget=forms.TextInput(attrs={"autocomplete": "tel", "type": "tel", "inputmode": "tel", "enterkeyhint": "next", "placeholder": "+27"}))
    study_path = forms.ChoiceField(choices=STUDY_CHOICES, widget=forms.RadioSelect)
    level = forms.ChoiceField(choices=LEVELS, widget=forms.RadioSelect)
    github_url = forms.URLField(max_length=200, label="GitHub profile URL", widget=forms.URLInput(attrs={"autocomplete": "url", "autocapitalize": "none", "spellcheck": "false", "enterkeyhint": "next", "placeholder": "https://github.com/username"}), help_text="Use the HTTPS link to your GitHub profile, not a repository. BIH uses it to connect learning with practical contributions.")
    password1 = forms.CharField(label="Password", max_length=128, strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "enterkeyhint": "next"}))
    password2 = forms.CharField(label="Confirm password", max_length=128, strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "enterkeyhint": "go"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].help_text = password_validators_help_text_html()
        lengths = [validator.min_length for validator in get_default_password_validators()
                   if isinstance(validator, MinimumLengthValidator)]
        if lengths:
            self.fields["password1"].widget.attrs["minlength"] = max(lengths)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean_cellphone(self):
        value = self.cleaned_data["cellphone"]
        if not re.fullmatch(r"\+?[0-9][0-9 ()-]{6,28}", value) or not 7 <= sum(c.isdigit() for c in value) <= 15:
            raise ValidationError("Enter a valid phone number.")
        return value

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
    email = forms.CharField(max_length=150, label="Email or username", widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none", "spellcheck": "false", "inputmode": "text", "enterkeyhint": "next", "placeholder": "Enter email or username"}))
    password = forms.CharField(max_length=128, strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "enterkeyhint": "go", "placeholder": "Enter password"}))

class RecoveryForm(PasswordResetForm):
    def get_users(self, email):
        # Avoid delivering reset links for multiple legacy accounts sharing an address.
        if User.objects.filter(email__iexact=email).count() != 1:
            return iter(())
        return super().get_users(email)

    def save(self, *args, **kwargs):
        if settings.BIH_RESET_DOMAIN:
            kwargs["domain_override"] = settings.BIH_RESET_DOMAIN
            kwargs["use_https"] = True
        return super().save(*args, **kwargs)
