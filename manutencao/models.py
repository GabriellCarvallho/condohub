from django.db import models

from contas.models import Usuario


class SituacaoServico(models.TextChoices):
    PENDENTE = "PENDENTE", "Pendente"
    EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
    CONCLUIDO = "CONCLUIDO", "Concluído"


class ServicoManutencao(models.Model):
    descricao = models.TextField()
    data = models.DateField()
    situacao = models.CharField(
        max_length=12, choices=SituacaoServico.choices, default=SituacaoServico.PENDENTE
    )
    responsavel = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="servicos")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.descricao
