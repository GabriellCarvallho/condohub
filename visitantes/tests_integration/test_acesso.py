from django.test import TestCase

from contas.models import Papel
from core.testes.contratos import ContratoAcesso
from core.testes.matriz_acesso import MATRIZ


class AutorizacoesAccessTests(ContratoAcesso, TestCase):
    url_name = "visitantes:autorizacoes"
    papeis_permitidos = MATRIZ[url_name]


class NovaAutorizacaoAccessTests(ContratoAcesso, TestCase):
    url_name = "visitantes:autorizacao_nova"
    papeis_permitidos = MATRIZ[url_name]


class HistoricoAccessTests(ContratoAcesso, TestCase):
    url_name = "visitantes:historico"
    papeis_permitidos = MATRIZ[url_name]


class OperacaoAccessTests(TestCase):
    def test_morador_cannot_register_entry(self):
        from django.urls import reverse

        from core.testes.fabricas import criar_usuario

        self.client.force_login(criar_usuario(Papel.MORADOR))
        response = self.client.post(reverse("visitantes:entrada", args=[99999]))
        self.assertEqual(response.status_code, 403)
