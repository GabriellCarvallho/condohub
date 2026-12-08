"""URLs de comunicados — dono: Gabriel (2G)."""

from django.urls import path

from comunicados import views

app_name = "comunicados"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("novo/", views.novo, name="novo"),
]
