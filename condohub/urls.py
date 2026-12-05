"""URLs raiz — dono: dupla. Todos os apps já incluídos; cada dono só mexe no urls.py do seu app."""

from django.contrib import admin
from django.urls import include, path

from condohub.saude import saude

urlpatterns = [
    path("admin/", admin.site.urls),
    path("saude/", saude, name="saude"),
    path("contas/", include("contas.urls")),
    path("", include("dashboard.urls")),
    path("condominio/", include("condominio.urls")),
    path("comunicados/", include("comunicados.urls")),
    path("ocorrencias/", include("ocorrencias.urls")),
    path("manutencao/", include("manutencao.urls")),
    path("reservas/", include("reservas.urls")),
    path("visitantes/", include("visitantes.urls")),
]
