from django.urls import path

from . import views

app_name = "manutencao"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("novo/", views.novo, name="novo"),
    path("<int:servico_id>/", views.detalhe, name="detalhe"),
]
