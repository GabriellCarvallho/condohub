from django.urls import reverse

from contas.models import Papel
from core.painel import Indicador

from .models import ServicoManutencao, SituacaoServico


class ProvedorManutencao:
    def indicadores(self, usuario) -> list[Indicador]:
        if usuario.papel not in {Papel.SINDICO, Papel.FUNCIONARIO}:
            return []
        total = ServicoManutencao.objects.filter(situacao=SituacaoServico.PENDENTE).count()
        return [Indicador("Serviços pendentes", total, reverse("manutencao:lista"))]
