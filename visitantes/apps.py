from django.apps import AppConfig


class VisitantesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "visitantes"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu, registrar_provedor

        from .painel import ProvedorVisitantes

        registrar_provedor("visitantes", ProvedorVisitantes())
        registrar_menu(
            ItemMenu(
                "Autorizações de visitantes",
                "visitantes:autorizacoes",
                frozenset(Papel),
                "Portaria",
            )
        )
        registrar_menu(
            ItemMenu(
                "Nova autorização",
                "visitantes:autorizacao_nova",
                frozenset({Papel.MORADOR}),
                "Portaria",
            )
        )
        registrar_menu(
            ItemMenu(
                "Visitantes presentes",
                "visitantes:presentes",
                frozenset({Papel.SINDICO, Papel.FUNCIONARIO}),
                "Portaria",
            )
        )
        registrar_menu(
            ItemMenu(
                "Histórico de acessos",
                "visitantes:historico",
                frozenset({Papel.SINDICO, Papel.FUNCIONARIO}),
                "Portaria",
            )
        )
