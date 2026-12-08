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
    path("moradores/", views.moradores, name="moradores"),
    path("moradores/novo/", views.morador_novo, name="morador_novo"),
    path("moradores/<int:morador_id>/editar/", views.morador_editar, name="morador_editar"),
    path("meu-cadastro/", views.meu_cadastro_view, name="meu_cadastro"),
]
