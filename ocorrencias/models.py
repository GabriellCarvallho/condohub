from django.db import models
from django.utils import timezone

from contas.models import Usuario


class EstadoOcorrencia(models.TextChoices):
    ABERTA = "ABERTA", "Aberta"
    EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
    RESOLVIDA = "RESOLVIDA", "Resolvida"


class Ocorrencia(models.Model):
    titulo = models.CharField(max_length=150)
    descricao = models.TextField()
    autor = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="ocorrencias")
    estado = models.CharField(
        max_length=12, choices=EstadoOcorrencia.choices, default=EstadoOcorrencia.ABERTA
    )
    aberta_em = models.DateTimeField(default=timezone.now)
    atualizada_em = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.titulo


TRANSICOES: dict[str, set[str]] = {
    EstadoOcorrencia.ABERTA: {
        EstadoOcorrencia.EM_ANDAMENTO,
        EstadoOcorrencia.RESOLVIDA,
    },
    EstadoOcorrencia.EM_ANDAMENTO: {EstadoOcorrencia.RESOLVIDA},
    EstadoOcorrencia.RESOLVIDA: set(),
}
