from django.contrib import admin

from comunicados.models import Comunicado


@admin.register(Comunicado)
class ComunicadoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "autor", "publicado_em")
