from unittest import mock

from django.test import TestCase

from contas.models import Papel
from contas.painel import ProvedorContas
from core import painel
from core.painel import Indicador, ItemMenu
from core.testes.contratos import ContratoAcesso, ContratoProvedor
from core.testes.fabricas import criar_usuario


class ProvedorSoSindico:
    def indicadores(self, usuario):
        if usuario.papel == Papel.SINDICO:
            return [Indicador("Só do síndico", 1)]
        return []


class ProvedorSoMorador:
    def indicadores(self, usuario):
        if usuario.papel == Papel.MORADOR:
            return [Indicador("Só do morador", 2)]
        return []


class TesteAcessoPainel(ContratoAcesso, TestCase):
    url_name = "dashboard:inicio"
    papeis_permitidos = set(Papel)


class TestePainelComProvedoresFalsos(TestCase):
    def setUp(self):
        patcher = mock.patch.dict(painel._provedores, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        painel.registrar_provedor("falso_sindico", ProvedorSoSindico())
        painel.registrar_provedor("falso_morador", ProvedorSoMorador())

    def test_cada_papel_ve_so_o_seu(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.get("/")
        self.assertContains(resposta, "Só do síndico")
        self.assertNotContains(resposta, "Só do morador")

        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get("/")
        self.assertContains(resposta, "Só do morador")
        self.assertNotContains(resposta, "Só do síndico")

    def test_sem_indicadores_mostra_mensagem(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        self.assertContains(self.client.get("/"), "Nenhum indicador disponível")


class TesteRegistros(TestCase):
    @mock.patch.dict(painel._provedores, clear=True)
    def test_provedor_repetido_da_value_error(self):
        painel.registrar_provedor("x", ProvedorSoSindico())
        with self.assertRaises(ValueError):
            painel.registrar_provedor("x", ProvedorSoMorador())

    @mock.patch.dict(painel._provedores, clear=True)
    def test_provedores_em_ordem_de_registro(self):
        painel.registrar_provedor("a", ProvedorSoSindico())
        painel.registrar_provedor("b", ProvedorSoMorador())
        self.assertEqual([nome for nome, _ in painel.provedores()], ["a", "b"])

    @mock.patch.dict(painel._menu, clear=True)
    def test_menu_repetido_da_value_error(self):
        item = ItemMenu("Painel", "dashboard:inicio", frozenset(Papel))
        painel.registrar_menu(item)
        with self.assertRaises(ValueError):
            painel.registrar_menu(item)


class TesteProvedorContas(ContratoProvedor, TestCase):
    nome = "contas"
    provedor = ProvedorContas()

    def test_sindico_ve_moradores_cadastrados(self):
        criar_usuario(Papel.MORADOR)
        criar_usuario(Papel.MORADOR)
        criar_usuario(Papel.MORADOR, is_active=False)
        indicadores = self.provedor.indicadores(criar_usuario(Papel.SINDICO))
        self.assertEqual(indicadores, [Indicador("Moradores cadastrados", 2)])

    def test_outros_papeis_nao_veem(self):
        for papel in (Papel.FUNCIONARIO, Papel.MORADOR):
            with self.subTest(papel=papel):
                self.assertEqual(self.provedor.indicadores(criar_usuario(papel)), [])