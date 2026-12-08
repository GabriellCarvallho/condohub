from django.contrib import admin

from condominio.models import Apartamento, Morador


@admin.register(Apartamento)
class ApartamentoAdmin(admin.ModelAdmin):
    list_display = ("bloco", "numero")
    search_fields = ("bloco", "numero")


@admin.register(Morador)
class MoradorAdmin(admin.ModelAdmin):
    list_display = ("usuario", "apartamento")
    list_select_related = ("usuario", "apartamento")
