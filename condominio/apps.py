from django.apps import AppConfig


class CondominioConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "condominio"
    verbose_name = "Condomínio"

    def ready(self):
        from contas.models import Papel
        from core.painel import ItemMenu, registrar_menu, registrar_provedor

        from .painel import ProvedorCondominio

        registrar_provedor("condominio", ProvedorCondominio())
        sindico = frozenset({Papel.SINDICO})
        registrar_menu(ItemMenu("Apartamentos", "condominio:apartamentos", sindico, "Condomínio"))
        registrar_menu(ItemMenu("Moradores", "condominio:moradores", sindico, "Condomínio"))
        registrar_menu(
            ItemMenu(
                "Meu cadastro", "condominio:meu_cadastro", frozenset({Papel.MORADOR}), "Condomínio"
            )
        )
