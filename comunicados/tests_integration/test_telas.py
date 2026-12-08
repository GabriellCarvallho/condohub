"""Testes de integração de comunicados — parte 2G (HU06)."""

from unittest import mock

from django.test import TestCase
from django.urls import reverse

from comunicados.models import Comunicado
from comunicados.servicos import publicar_comunicado
from contas.models import Papel
from core.excecoes import DadosInvalidos
from core.testes.contratos import ContratoAcesso
from core.testes.fabricas import criar_usuario
from core.testes.matriz_acesso import MATRIZ


class TesteAcessoLista(ContratoAcesso, TestCase):
    url_name = "comunicados:lista"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoNovo(ContratoAcesso, TestCase):
    url_name = "comunicados:novo"
    papeis_permitidos = MATRIZ[url_name]


class TesteAutorizacaoConfereBanco(TestCase):
    """HU06.5: moradores e funcionários não publicam — confere a resposta E o banco."""

    def test_morador_e_funcionario_recebem_403_e_nada_e_gravado(self):
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                resposta = self.client.post(
                    reverse("comunicados:novo"), {"titulo": "Aviso", "conteudo": "Texto"}
                )
                self.assertEqual(resposta.status_code, 403)
                self.assertFalse(Comunicado.objects.exists())

    def test_anonimo_vai_para_o_login_e_nada_e_gravado(self):
        resposta = self.client.post(reverse("comunicados:novo"), {"titulo": "x", "conteudo": "y"})
        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(Comunicado.objects.exists())


class TesteTelasComunicados(TestCase):
    def test_caminho_que_funciona_sindico_publica_e_ve_na_lista(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.post(
            reverse("comunicados:novo"),
            {"titulo": "Assembleia", "conteudo": "Sábado às 10h"},
            follow=True,
        )
        self.assertRedirects(resposta, reverse("comunicados:lista"))
        self.assertContains(resposta, "Comunicado publicado.")
        self.assertContains(resposta, "Assembleia")
        self.assertContains(resposta, "Publicado em")
        self.assertEqual(Comunicado.objects.count(), 1)

    def test_formulario_em_branco_nao_publica(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.post(reverse("comunicados:novo"), {"titulo": " ", "conteudo": " "})
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Comunicado.objects.exists())

    def test_erro_do_servico_volta_ao_formulario(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        with mock.patch(
            "comunicados.views.publicar_comunicado",
            side_effect=DadosInvalidos({"titulo": "Recusado."}),
        ):
            resposta = self.client.post(
                reverse("comunicados:novo"), {"titulo": "x", "conteudo": "y"}
            )
        self.assertContains(resposta, "Recusado.")

    def test_morador_le_mas_nao_ve_botao_de_publicar(self):
        publicar_comunicado(criar_usuario(Papel.SINDICO), "Aviso", "Conteúdo")
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get(reverse("comunicados:lista"))
        self.assertContains(resposta, "Aviso")
        self.assertNotContains(resposta, "Novo comunicado")

    def test_lista_vazia(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        self.assertContains(self.client.get(reverse("comunicados:lista")), "Nenhum comunicado")

    def test_menu_tem_comunicados_para_todos(self):
        for papel in Papel:
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                self.assertContains(self.client.get("/"), ">Comunicados</a>")
