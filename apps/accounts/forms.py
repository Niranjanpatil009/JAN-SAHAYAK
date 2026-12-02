from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .models import User


class BootstrapMixin:
    """Adds Bootstrap classes (and the red 'invalid' state after validation) to every widget."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            f.widget.attrs["class"] = "form-check-input" if isinstance(f.widget, forms.CheckboxInput) else "form-control"

    def full_clean(self):
        super().full_clean()
        for name in self.errors:
            if name in self.fields:
                self.fields[name].widget.attrs["class"] += " is-invalid"
                self.fields[name].widget.attrs["aria-invalid"] = "true"


class RegistrationForm(BootstrapMixin, UserCreationForm):
    consent = forms.BooleanField(required=True, error_messages={"required": _("You must agree to the privacy notice to create an account.")})

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("full_name", "email")

    def __init__(self, *a, language="en", **k):
        super().__init__(*a, **k)
        self.language = language
        self.fields["full_name"].label = _("Full name")
        self.fields["email"].label = _("Email address")
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["full_name"].widget.attrs["autocomplete"] = "name"

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("An account with this email already exists."))
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.consent_at, user.consent_version = timezone.now(), settings.PRIVACY_POLICY_VERSION
        user.preferred_language = self.language if self.language in dict(settings.LANGUAGES) else "en"
        if commit: user.save()
        return user


class EmailAuthenticationForm(BootstrapMixin, AuthenticationForm):
    username = forms.EmailField(label=_("Email address"), widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}))

    def clean_username(self):
        return self.cleaned_data["username"].lower()      # e-mails are stored lower-case, so "Asha@Example.com" must still log in


class DeleteAccountForm(BootstrapMixin, forms.Form):
    password = forms.CharField(label=_("Your password"), widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    understand = forms.BooleanField(label=_("I understand this cannot be undone"))

    def __init__(self, *a, user, **k):
        super().__init__(*a, **k)
        self.user = user

    def clean_password(self):
        if not self.user.check_password(self.cleaned_data["password"]):
            raise forms.ValidationError(_("Incorrect password."))
        return self.cleaned_data["password"]
