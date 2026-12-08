from django.apps import AppConfig


class OcorrenciasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "ocorrencias"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu, registrar_provedor

        from .painel import ProvedorOcorrencias

        registrar_provedor("ocorrencias", ProvedorOcorrencias())
        registrar_menu(ItemMenu("Ocorrências", "ocorrencias:lista", frozenset(Papel), "Dia a dia"))
