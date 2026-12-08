"""Itens de menu de reservas por papel — parte 3G."""

from django.test import TestCase

from contas.models import Papel
from core.testes.fabricas import criar_usuario


class TesteMenuReservas(TestCase):
    def test_morador(self):
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get("/")
        self.assertContains(resposta, ">Áreas comuns</a>")
        self.assertContains(resposta, ">Minhas reservas</a>")
        self.assertNotContains(resposta, ">Reservas</a>")

    def test_sindico(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.get("/")
        self.assertContains(resposta, ">Reservas</a>")
        self.assertNotContains(resposta, ">Minhas reservas</a>")

    def test_funcionario_so_ve_areas(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        resposta = self.client.get("/")
        self.assertContains(resposta, ">Áreas comuns</a>")
        self.assertNotContains(resposta, "reservas</a>")
