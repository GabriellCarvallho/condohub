"""Itens de menu do condomínio por papel — parte 2G."""

from django.test import TestCase

from contas.models import Papel
from core.testes.fabricas import criar_usuario


class TesteMenuCondominio(TestCase):
    def test_sindico_ve_apartamentos_e_moradores(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.get("/")
        self.assertContains(resposta, ">Apartamentos</a>")
        self.assertContains(resposta, ">Moradores</a>")
        self.assertNotContains(resposta, ">Meu cadastro</a>")

    def test_morador_ve_so_meu_cadastro(self):
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get("/")
        self.assertContains(resposta, ">Meu cadastro</a>")
        self.assertNotContains(resposta, ">Apartamentos</a>")

    def test_funcionario_nao_ve_itens_do_condominio(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        resposta = self.client.get("/")
        self.assertNotContains(resposta, ">Apartamentos</a>")
        self.assertNotContains(resposta, ">Meu cadastro</a>")
