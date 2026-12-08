from django.urls import path

from . import views

app_name = "reservas"

urlpatterns = [
    path("areas/", views.AreaListaView.as_view(), name="areas"),
    path("areas/nova/", views.AreaNovaView.as_view(), name="area_nova"),
    path("areas/<int:pk>/editar/", views.AreaEditarView.as_view(), name="area_editar"),
    path("nova/", views.ReservaNovaView.as_view(), name="nova"),
    path("minhas/", views.MinhasReservasView.as_view(), name="minhas"),
    path("todas/", views.TodasReservasView.as_view(), name="todas"),
]
