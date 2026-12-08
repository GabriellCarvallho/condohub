from django.urls import path

from . import views

app_name = "visitantes"

urlpatterns = [
    path("", views.autorizacoes, name="autorizacoes"),
    path("nova/", views.autorizacao_nova, name="autorizacao_nova"),
    path("entrada/<int:autorizacao_id>/", views.entrada, name="entrada"),
    path("saida/<int:registro_id>/", views.saida, name="saida"),
    path("historico/", views.historico, name="historico"),
    path("presentes/", views.presentes, name="presentes"),
]
