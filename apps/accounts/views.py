from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import translation
from django.utils.translation import gettext as _
from django.views.generic import FormView
from .forms import DeleteAccountForm, RegistrationForm


class RegisterView(FormView):
    template_name = "accounts/register.html"
    form_class = RegistrationForm

    def dispatch(self, request, *a, **k):
        if request.user.is_authenticated:
            return redirect("dashboard")
        return super().dispatch(request, *a, **k)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "language": translation.get_language() or "en"}

    def form_valid(self, form):
        from apps.profiles.models import CitizenProfile      # imported here: accounts must not depend on profiles at import time
        user = form.save()
        CitizenProfile.objects.create(user=user)
        login(self.request, user)
        messages.success(self.request, _("Welcome! Please complete your profile so we can find schemes for you."))
        return redirect("profile_step", step=1)


class DeleteAccountView(LoginRequiredMixin, FormView):
    """Permanently deletes the account; the profile goes with it (database CASCADE)."""
    template_name = "accounts/delete_account.html"
    form_class = DeleteAccountForm
    success_url = reverse_lazy("home")

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "user": self.request.user}

    def form_valid(self, form):
        user = self.request.user
        logout(self.request)
        user.delete()
        messages.success(self.request, _("Your account and all profile data have been permanently deleted."))
        return super().form_valid(form)
