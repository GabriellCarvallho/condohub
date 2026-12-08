from datetime import date

from django.test import TestCase

from contas.models import Papel
from core.painel import Indicador
from core.testes.contratos import ContratoProvedor
from core.testes.fabricas import criar_usuario
from visitantes.models import Apartamento, AutorizacaoVisita, RegistroAcesso
from visitantes.painel import ProvedorVisitantes


class VisitantesProviderContractTests(ContratoProvedor, TestCase):
    nome = "visitantes"
    provedor = ProvedorVisitantes()


class VisitantesProviderTests(TestCase):
    def test_provider_reports_present_and_future_authorizations(self):
        morador = criar_usuario(Papel.MORADOR)
        funcionario = criar_usuario(Papel.FUNCIONARIO)
        apartamento = Apartamento.objects.create(bloco="A", numero="101", morador=morador)
        autorizacao = AutorizacaoVisita.objects.create(
            nome_visitante="Visitante",
            data_prevista=date.today(),
            apartamento=apartamento,
            autorizado_por=morador,
        )
        RegistroAcesso.objects.create(autorizacao=autorizacao, entrada_por=funcionario)
        indicador = ProvedorVisitantes().indicadores(funcionario)[0]
        self.assertIsInstance(indicador, Indicador)
        self.assertEqual(indicador.valor, 1)
        self.assertEqual(ProvedorVisitantes().indicadores(morador)[0].valor, 1)

    def test_provider_hides_operational_indicator_from_morador(self):
        self.assertEqual(
            ProvedorVisitantes().indicadores(criar_usuario(Papel.MORADOR))[0].rotulo,
            "Minhas autorizações futuras",
        )
