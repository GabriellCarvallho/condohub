"""Indicadores do condomínio no painel — parte 2G."""

from django.urls import reverse

from contas.models import Papel
from core.painel import Indicador

from .models import Apartamento, Morador


class ProvedorCondominio:
    """Síndico: total de apartamentos e quantos estão sem morador.
    Morador: o próprio apartamento. Funcionário: nada."""

    def indicadores(self, usuario) -> list[Indicador]:
        papel = getattr(usuario, "papel", None)
        if papel == Papel.SINDICO:
            url = reverse("condominio:apartamentos")
            return [
                Indicador("Apartamentos cadastrados", Apartamento.objects.count(), url),
                Indicador(
                    "Moradores cadastrados",
                    Morador.objects.count(),
                    reverse("condominio:moradores"),
                ),
                Indicador(
                    "Apartamentos sem morador",
                    Apartamento.objects.filter(moradores__isnull=True).count(),
                    url,
                ),
            ]
        if papel == Papel.MORADOR:
            morador = Morador.objects.select_related("apartamento").filter(usuario=usuario).first()
            if morador:
                url = reverse("condominio:meu_cadastro")
                return [Indicador("Meu apartamento", str(morador.apartamento), url)]
        return []
