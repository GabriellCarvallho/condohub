from django.urls import path

from . import views

app_name = "ocorrencias"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("nova/", views.nova, name="nova"),
    path("<int:ocorrencia_id>/", views.detalhe, name="detalhe"),
]
