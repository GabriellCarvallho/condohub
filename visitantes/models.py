from django.conf import settings
from django.db import models
from django.utils import timezone

try:
    from condominio.models import Apartamento
except ImportError:

    class Apartamento(models.Model):
        """Fallback mínimo enquanto o contrato de 2G não está na main."""

        bloco = models.CharField(max_length=10, blank=True, default="")
        numero = models.CharField(max_length=10)
        morador = models.OneToOneField(
            settings.AUTH_USER_MODEL,
            on_delete=models.PROTECT,
            null=True,
            blank=True,
            related_name="apartamento_fallback",
        )

        class Meta:
            constraints = [
                models.UniqueConstraint(
                    fields=["bloco", "numero"],
                    name="visitantes_apartamento_bloco_numero_unico",
                )
            ]

        def __str__(self) -> str:
            return f"{self.bloco} {self.numero}".strip()


class AutorizacaoVisita(models.Model):
    nome_visitante = models.CharField(max_length=120)
    data_prevista = models.DateField()
    apartamento = models.ForeignKey(
        Apartamento, on_delete=models.PROTECT, related_name="autorizacoes_visitantes"
    )
    autorizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="autorizacoes_visitantes",
    )
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data_prevista", "nome_visitante", "id"]

    def __str__(self) -> str:
        return self.nome_visitante


class RegistroAcesso(models.Model):
    autorizacao = models.ForeignKey(
        AutorizacaoVisita, on_delete=models.PROTECT, related_name="acessos"
    )
    entrada_em = models.DateTimeField(default=timezone.now)
    saida_em = models.DateTimeField(null=True, blank=True)
    entrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="entradas_visitantes"
    )
    saida_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="saidas_visitantes",
    )

    class Meta:
        ordering = ["-entrada_em", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["autorizacao"],
                condition=models.Q(saida_em__isnull=True),
                name="uma_entrada_aberta_por_autorizacao",
            )
        ]

    def __str__(self) -> str:
        return f"Acesso de {self.autorizacao.nome_visitante}"
