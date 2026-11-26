"""URLs do painel. Rodada 0: placeholder para LOGIN_REDIRECT_URL; a parte 1G substitui a view."""

from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.generic import TemplateView

app_name = "dashboard"

urlpatterns = [
    path(
        "",
        login_required(TemplateView.as_view(template_name="dashboard/inicio.html")),
        name="inicio",
    ),
]
