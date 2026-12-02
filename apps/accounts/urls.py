from django.contrib.auth import views as auth_views
from django.urls import path
from .forms import EmailAuthenticationForm
from .views import DeleteAccountView, RegisterView

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html", authentication_form=EmailAuthenticationForm, redirect_authenticated_user=True), name="login"),
    path("register/", RegisterView.as_view(), name="register"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),           # POST only (Django 5)
    path("account/delete/", DeleteAccountView.as_view(), name="account_delete"),
]
