"""Indicador de comunicados no painel — parte 2G."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.painel import Indicador

from .models import Comunicado


class ProvedorComunicados:
    """Todo usuário autenticado vê quantos comunicados saíram nos últimos 7 dias."""

    def indicadores(self, usuario) -> list[Indicador]:
        if not getattr(usuario, "is_authenticated", False):
            return []
        desde = timezone.now() - timedelta(days=7)
        recentes = Comunicado.objects.filter(publicado_em__gte=desde).count()
        return [Indicador("Comunicados nos últimos 7 dias", recentes, reverse("comunicados:lista"))]
