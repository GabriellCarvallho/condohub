from datetime import date

from django.test import TestCase

from contas.models import Papel
from core.painel import Indicador
from core.testes.contratos import ContratoProvedor
from core.testes.fabricas import criar_usuario
from manutencao.painel import ProvedorManutencao
from manutencao.servicos import registrar_servico


class ManutencaoProviderContractTests(ContratoProvedor, TestCase):
    nome = "manutencao"
    provedor = ProvedorManutencao()


class ManutencaoProviderTests(TestCase):
    def test_provider_returns_pending_count_for_staff_roles(self):
        provedor = ProvedorManutencao()
        funcionario = criar_usuario(Papel.FUNCIONARIO)
        sindico = criar_usuario(Papel.SINDICO)
        registrar_servico(funcionario, "Pendente", date.today())

        for usuario in (funcionario, sindico):
            with self.subTest(papel=usuario.papel):
                indicadores = provedor.indicadores(usuario)
                self.assertIsInstance(indicadores[0], Indicador)
                self.assertEqual(indicadores[0].valor, 1)

    def test_provider_hides_indicator_from_morador(self):
        self.assertEqual(ProvedorManutencao().indicadores(criar_usuario(Papel.MORADOR)), [])
