"""URLs de contas. Rodada 0 fixa os NOMES (contrato); a parte 1G personaliza views e templates."""

from django.contrib.auth import views as auth_views
from django.urls import path

app_name = "contas"

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="contas/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),  # só POST (Django 5+)
]
