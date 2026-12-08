"""Testes unitários de comunicados — parte 2G (HU06)."""

from datetime import timedelta

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.utils import timezone

from comunicados.models import Comunicado
from comunicados.servicos import listar_comunicados, publicar_comunicado
from contas.models import Papel
from core.excecoes import DadosInvalidos, PermissaoNegada
from core.testes.fabricas import criar_usuario


class TestePublicarComunicado(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)

    def test_caminho_que_funciona_publica_com_autor_e_data(self):
        antes = timezone.now()
        comunicado = publicar_comunicado(self.sindico, " Manutenção ", " Elevador parado ")
        self.assertEqual(
            (comunicado.titulo, comunicado.conteudo), ("Manutenção", "Elevador parado")
        )
        self.assertEqual(comunicado.autor, self.sindico)
        self.assertGreaterEqual(comunicado.publicado_em, antes)
        self.assertEqual(str(comunicado), "Manutenção")

    def test_recusa_morador_e_funcionario_e_nao_grava(self):
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel), self.assertRaises(PermissaoNegada):
                publicar_comunicado(criar_usuario(papel), "Aviso", "Texto")
        self.assertFalse(Comunicado.objects.exists())

    def test_titulo_e_conteudo_obrigatorios(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            publicar_comunicado(self.sindico, " ", "")
        self.assertEqual(set(ctx.exception.erros), {"titulo", "conteudo"})
        self.assertFalse(Comunicado.objects.exists())

    def test_titulo_longo(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            publicar_comunicado(self.sindico, "x" * 151, "ok")
        self.assertIn("titulo", ctx.exception.erros)


class TesteListarComunicados(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)

    def test_mais_recentes_primeiro(self):
        primeiro = publicar_comunicado(self.sindico, "Primeiro", "x")
        segundo = publicar_comunicado(self.sindico, "Segundo", "x")
        primeiro.publicado_em = timezone.now() - timedelta(days=1)
        primeiro.save()
        self.assertEqual(list(listar_comunicados(self.sindico)), [segundo, primeiro])

    def test_mesmo_horario_desempata_pelo_mais_novo(self):
        agora = timezone.now()
        a = Comunicado.objects.create(
            titulo="A", conteudo="x", autor=self.sindico, publicado_em=agora
        )
        b = Comunicado.objects.create(
            titulo="B", conteudo="x", autor=self.sindico, publicado_em=agora
        )
        self.assertEqual(list(listar_comunicados(self.sindico)), [b, a])

    def test_todos_os_papeis_leem(self):
        publicar_comunicado(self.sindico, "Aviso", "x")
        for papel in Papel:
            with self.subTest(papel=papel):
                self.assertEqual(listar_comunicados(criar_usuario(papel)).count(), 1)

    def test_anonimo_nao_le(self):
        with self.assertRaises(PermissaoNegada):
            listar_comunicados(AnonymousUser())
