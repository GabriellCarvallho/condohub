from django.apps import AppConfig


class ReservasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "reservas"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu, registrar_provedor

        from .painel import ProvedorReservas

        registrar_provedor("reservas", ProvedorReservas())
        registrar_menu(ItemMenu("Áreas comuns", "reservas:areas", frozenset(Papel), "Reservas"))
        registrar_menu(
            ItemMenu("Minhas reservas", "reservas:minhas", frozenset({Papel.MORADOR}), "Reservas")
        )
        registrar_menu(
            ItemMenu("Reservas", "reservas:todas", frozenset({Papel.SINDICO}), "Reservas")
        )
