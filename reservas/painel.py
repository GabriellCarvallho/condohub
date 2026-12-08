"""Indicadores de reservas no painel — parte 3G."""

from django.urls import reverse
from django.utils import timezone

from contas.models import Papel
from core.painel import Indicador

from .models import Reserva


class ProvedorReservas:
    """Morador: suas próximas reservas. Síndico: reservas de hoje. Funcionário: nada."""

    def indicadores(self, usuario) -> list[Indicador]:
        papel = getattr(usuario, "papel", None)
        hoje = timezone.localdate()
        if papel == Papel.MORADOR:
            total = Reserva.objects.filter(morador=usuario, data__gte=hoje).count()
            return [Indicador("Minhas próximas reservas", total, reverse("reservas:minhas"))]
        if papel == Papel.SINDICO:
            total = Reserva.objects.filter(data=hoje).count()
            url = reverse("reservas:todas") + f"?data={hoje.isoformat()}"
            return [Indicador("Reservas para hoje", total, url)]
        return []
