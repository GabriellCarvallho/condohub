from django.test import TestCase

from core.testes.contratos import ContratoAcesso
from core.testes.matriz_acesso import MATRIZ


class OcorrenciasListaAccessTests(ContratoAcesso, TestCase):
    url_name = "ocorrencias:lista"
    papeis_permitidos = MATRIZ[url_name]


class OcorrenciasNovaAccessTests(ContratoAcesso, TestCase):
    url_name = "ocorrencias:nova"
    papeis_permitidos = MATRIZ[url_name]


class OcorrenciasDetalheAccessTests(TestCase):
    def test_detail_of_missing_occurrence_returns_404_for_authenticated_user(self):
        from contas.models import Papel
        from core.testes.fabricas import criar_usuario

        self.client.force_login(criar_usuario(Papel.MORADOR))
        self.assertEqual(self.client.get("/ocorrencias/9999/").status_code, 404)
