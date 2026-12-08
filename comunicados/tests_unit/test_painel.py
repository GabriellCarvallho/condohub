"""Indicador de comunicados no painel — parte 2G."""

from datetime import timedelta

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.utils import timezone

from comunicados.painel import ProvedorComunicados
from comunicados.servicos import publicar_comunicado
from contas.models import Papel
from core.testes.contratos import ContratoProvedor
from core.testes.fabricas import criar_usuario


class TesteProvedorComunicados(ContratoProvedor, TestCase):
    nome = "comunicados"
    provedor = ProvedorComunicados()

    def test_conta_so_os_ultimos_7_dias(self):
        sindico = criar_usuario(Papel.SINDICO)
        publicar_comunicado(sindico, "Novo", "x")
        antigo = publicar_comunicado(sindico, "Antigo", "x")
        antigo.publicado_em = timezone.now() - timedelta(days=8)
        antigo.save()
        [indicador] = self.provedor.indicadores(criar_usuario(Papel.MORADOR))
        self.assertEqual(indicador.valor, 1)

    def test_anonimo_nao_ve(self):
        self.assertEqual(self.provedor.indicadores(AnonymousUser()), [])
