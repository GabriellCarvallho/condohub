"""URLs do condomínio — dono: Gabriel (2G)."""

from django.urls import path

from condominio import views

app_name = "condominio"

urlpatterns = [
    path("apartamentos/", views.apartamentos, name="apartamentos"),
    path("apartamentos/novo/", views.apartamento_novo, name="apartamento_novo"),
    path(
        "apartamentos/<int:apartamento_id>/editar/",
        views.apartamento_editar,
        name="apartamento_editar",
    ),
]
