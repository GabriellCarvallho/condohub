from django.core.management import call_command
from django.test import TestCase

from comunicados.models import Comunicado
from condominio.models import Apartamento, Morador
from contas.models import Usuario
from manutencao.models import ServicoManutencao
from ocorrencias.models import Ocorrencia
from reservas.models import AreaComum, Reserva
from visitantes.models import AutorizacaoVisita, RegistroAcesso


class PopularDemoTests(TestCase):
    def test_command_is_idempotent(self):
        call_command("popular_demo", verbosity=0)
        counts = self._counts()
        call_command("popular_demo", verbosity=0)
        self.assertEqual(counts, self._counts())
        self.assertEqual(Usuario.objects.filter(username__endswith=".demo").count(), 4)

    @staticmethod
    def _counts():
        return (
            Usuario.objects.count(),
            Apartamento.objects.count(),
            Morador.objects.count(),
            AreaComum.objects.count(),
            Reserva.objects.count(),
            Comunicado.objects.count(),
            Ocorrencia.objects.count(),
            ServicoManutencao.objects.count(),
            AutorizacaoVisita.objects.count(),
            RegistroAcesso.objects.count(),
        )
