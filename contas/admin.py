from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from contas.models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = (*UserAdmin.fieldsets, ("CondoHub", {"fields": ("papel", "telefone")}))
    add_fieldsets = (*UserAdmin.add_fieldsets, ("CondoHub", {"fields": ("papel",)}))
    list_display = ("username", "first_name", "papel", "is_active")
    list_filter = ("papel", "is_active")
