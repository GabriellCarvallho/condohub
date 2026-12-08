from django.contrib import admin

from reservas.models import AreaComum, Reserva


@admin.register(AreaComum)
class AreaComumAdmin(admin.ModelAdmin):
    list_display = ("nome", "ativa")


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("area", "data", "inicio", "fim", "morador")
    list_filter = ("area", "data")
