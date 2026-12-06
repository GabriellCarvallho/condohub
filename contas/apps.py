from django.apps import AppConfig


class ContasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "contas"

    def ready(self):
        from contas.painel import ProvedorContas
        from core.painel import registrar_provedor

        registrar_provedor("contas", ProvedorContas())
