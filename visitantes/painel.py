from django.urls import reverse
from django.utils import timezone

from contas.models import Papel
from core.painel import Indicador

from .servicos import listar_autorizacoes, visitantes_presentes


class ProvedorVisitantes:
    def indicadores(self, usuario) -> list[Indicador]:
        if usuario.papel in {Papel.SINDICO, Papel.FUNCIONARIO}:
            total = visitantes_presentes(usuario).count()
            return [
                Indicador(
                    rotulo="Visitantes no condomínio agora",
                    valor=total,
                    url=reverse("visitantes:presentes"),
                )
            ]
        if usuario.papel == Papel.MORADOR:
            total = (
                listar_autorizacoes(usuario).filter(data_prevista__gte=timezone.localdate()).count()
            )
            return [
                Indicador(
                    rotulo="Minhas autorizações futuras",
                    valor=total,
                    url=reverse("visitantes:autorizacoes"),
                )
            ]
        return []
