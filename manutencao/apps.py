from django.apps import AppConfig


class ManutencaoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "manutencao"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu, registrar_provedor

        from .painel import ProvedorManutencao

        registrar_provedor("manutencao", ProvedorManutencao())
        registrar_menu(
            ItemMenu(
                "Manutenção",
                "manutencao:lista",
                frozenset({Papel.SINDICO, Papel.FUNCIONARIO}),
                "Dia a dia",
            )
        )
