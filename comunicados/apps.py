from django.apps import AppConfig


class ComunicadosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "comunicados"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu, registrar_provedor

        from .painel import ProvedorComunicados

        registrar_provedor("comunicados", ProvedorComunicados())
        registrar_menu(ItemMenu("Comunicados", "comunicados:lista", frozenset(Papel), "Dia a dia"))
