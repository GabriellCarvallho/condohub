"""Testes unitários da gestão de áreas comuns — parte 3G (RAD §2.1)."""

from unittest import mock

from django.db import IntegrityError
from django.test import TestCase

from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario
from reservas import servicos
from reservas.models import AreaComum


class TesteCadastrarArea(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)

    def test_caminho_que_funciona_cria_ativa(self):
        area = servicos.cadastrar_area(self.sindico, " Churrasqueira ", " Ao lado da piscina ")
        self.assertEqual(
            (area.nome, area.descricao, area.ativa), ("Churrasqueira", "Ao lado da piscina", True)
        )

    def test_nome_obrigatorio_e_longo(self):
        for nome in ("  ", "x" * 81):
            with self.subTest(tamanho=len(nome)), self.assertRaises(DadosInvalidos):
                servicos.cadastrar_area(self.sindico, nome)
        self.assertFalse(AreaComum.objects.exists())

    def test_nome_repetido_com_acento_maiuscula_ou_espacos(self):
        servicos.cadastrar_area(self.sindico, "Salão de festas")
        for nome in ("SALÃO DE FESTAS", "salão  de   festas", "  Salão de Festas  "):
            with self.subTest(nome=nome), self.assertRaises(DadosInvalidos) as ctx:
                servicos.cadastrar_area(self.sindico, nome)
            self.assertEqual(ctx.exception.erros["nome"], "Já existe uma área com esse nome.")
        self.assertEqual(AreaComum.objects.count(), 1)

    def test_so_sindico_cadastra(self):
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel), self.assertRaises(PermissaoNegada):
                servicos.cadastrar_area(criar_usuario(papel), "Quadra")
        self.assertFalse(AreaComum.objects.exists())

    def test_corrida_no_banco_vira_nome_repetido(self):
        with (
            mock.patch.object(AreaComum.objects, "create", side_effect=IntegrityError),
            self.assertRaises(DadosInvalidos),
        ):
            servicos.cadastrar_area(self.sindico, "Quadra")


class TesteAtualizarEListarAreas(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.morador = criar_usuario(Papel.MORADOR)
        self.salao = servicos.cadastrar_area(self.sindico, "Salão de festas")

    def test_renomeia_desativa_e_libera_o_nome_antigo(self):
        servicos.atualizar_area(
            self.sindico, self.salao.pk, nome="Espaço Gourmet", descricao="x", ativa=False
        )
        self.salao.refresh_from_db()
        self.assertEqual((self.salao.nome, self.salao.ativa), ("Espaço Gourmet", False))
        servicos.cadastrar_area(self.sindico, "Salão de festas")

    def test_manter_o_mesmo_nome_pode(self):
        servicos.atualizar_area(self.sindico, self.salao.pk, nome="Salão de festas")

    def test_renomear_para_nome_de_outra_area(self):
        outra = servicos.cadastrar_area(self.sindico, "Quadra")
        with self.assertRaises(DadosInvalidos):
            servicos.atualizar_area(self.sindico, outra.pk, nome="salão de festas")

    def test_corrida_ao_renomear(self):
        with (
            mock.patch.object(AreaComum, "save", side_effect=IntegrityError),
            self.assertRaises(DadosInvalidos),
        ):
            servicos.atualizar_area(self.sindico, self.salao.pk, nome="Quadra coberta")

    def test_so_sindico_atualiza(self):
        with self.assertRaises(PermissaoNegada):
            servicos.atualizar_area(self.morador, self.salao.pk, ativa=False)
        self.salao.refresh_from_db()
        self.assertTrue(self.salao.ativa)

    def test_area_inativa_some_para_quem_nao_e_sindico(self):
        servicos.atualizar_area(self.sindico, self.salao.pk, ativa=False)
        self.assertEqual(list(servicos.listar_areas(self.morador, apenas_ativas=False)), [])
        self.assertEqual(
            list(servicos.listar_areas(self.sindico, apenas_ativas=False)), [self.salao]
        )
        self.assertEqual(list(servicos.listar_areas(self.sindico)), [])
        with self.assertRaises(NaoEncontrado):
            servicos.obter_area(self.morador, self.salao.pk)

    def test_obter_inexistente(self):
        for invalido in (9999, "abc"):
            with self.subTest(invalido=invalido), self.assertRaises(NaoEncontrado):
                servicos.obter_area(self.sindico, invalido)
