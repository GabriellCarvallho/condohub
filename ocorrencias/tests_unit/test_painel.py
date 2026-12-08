from django.test import TestCase

from contas.models import Papel
from core.painel import Indicador
from core.testes.contratos import ContratoProvedor
from core.testes.fabricas import criar_usuario
from ocorrencias.models import EstadoOcorrencia
from ocorrencias.painel import ProvedorOcorrencias
from ocorrencias.servicos import registrar_ocorrencia


class OcorrenciasProviderContractTests(ContratoProvedor, TestCase):
    nome = "ocorrencias"
    provedor = ProvedorOcorrencias()


class OcorrenciasProviderTests(TestCase):
    def test_provider_returns_indicator_for_each_supported_role(self):
        provedor = ProvedorOcorrencias()
        morador = criar_usuario(Papel.MORADOR)
        sindico = criar_usuario(Papel.SINDICO)
        funcionario = criar_usuario(Papel.FUNCIONARIO)
        registrar_ocorrencia(morador, "Aberta", "Descrição")

        for usuario in (morador, sindico, funcionario):
            with self.subTest(papel=usuario.papel):
                indicadores = provedor.indicadores(usuario)
                self.assertIsInstance(indicadores, list)
                self.assertTrue(all(isinstance(item, Indicador) for item in indicadores))

        self.assertEqual(provedor.indicadores(morador)[0].valor, 1)
        self.assertEqual(provedor.indicadores(sindico)[0].valor, 1)

    def test_provider_ignores_resolved_occurrences(self):
        morador = criar_usuario(Papel.MORADOR)
        ocorrencia = registrar_ocorrencia(morador, "Resolvida", "Descrição")
        ocorrencia.estado = EstadoOcorrencia.RESOLVIDA
        ocorrencia.save(update_fields=["estado"])

        self.assertEqual(ProvedorOcorrencias().indicadores(morador)[0].valor, 0)
