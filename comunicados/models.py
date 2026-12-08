"""Comunicados do síndico — parte 2G (Gabriel)."""

from django.db import models
from django.utils import timezone

from contas.models import Usuario


class Comunicado(models.Model):
    """Aviso publicado pelo síndico e lido pelos usuários (HU06)."""

    titulo = models.CharField(max_length=150)
    conteudo = models.TextField()
    autor = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="comunicados")
    publicado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-publicado_em", "-id"]  # mais recentes primeiro (HU06.4)

    def __str__(self) -> str:
        return self.titulo
