from django.apps import AppConfig


class DashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "dashboard"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu

        registrar_menu(ItemMenu("Painel", "dashboard:inicio", frozenset(Papel)))
