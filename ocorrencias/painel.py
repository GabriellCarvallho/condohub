from django.urls import reverse

from contas.models import Papel
from core.painel import Indicador

from .models import EstadoOcorrencia, Ocorrencia


class ProvedorOcorrencias:
    def indicadores(self, usuario) -> list[Indicador]:
        if usuario.papel == Papel.MORADOR:
            total = Ocorrencia.objects.filter(autor=usuario, estado=EstadoOcorrencia.ABERTA).count()
            return [Indicador("Minhas ocorrências abertas", total, reverse("ocorrencias:lista"))]
        if usuario.papel in {Papel.SINDICO, Papel.FUNCIONARIO}:
            total = Ocorrencia.objects.filter(estado=EstadoOcorrencia.ABERTA).count()
            return [Indicador("Ocorrências abertas", total, reverse("ocorrencias:lista"))]
        return []
