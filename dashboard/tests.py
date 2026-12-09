from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase, override_settings
from django.urls import reverse

from contas.models import Papel
from contas.painel import ProvedorContas
from core import painel
from core.painel import Indicador, ItemMenu
from core.testes.contratos import ContratoAcesso, ContratoProvedor
from core.testes.fabricas import SENHA_TESTE, criar_usuario
from core.testes.matriz_acesso import MATRIZ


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
    papeis_permitidos = MATRIZ["dashboard:inicio"]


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
        self.assertEqual(
            indicadores, [Indicador("Moradores cadastrados", 2, "/condominio/moradores/")]
        )

    def test_outros_papeis_nao_veem(self):
        for papel in (Papel.FUNCIONARIO, Papel.MORADOR):
            with self.subTest(papel=papel):
                self.assertEqual(self.provedor.indicadores(criar_usuario(papel)), [])


class TesteMenu(TestCase):
    def setUp(self):
        patcher = mock.patch.dict(painel._menu, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        painel.registrar_menu(ItemMenu("Painel", "dashboard:inicio", frozenset(Papel)))
        painel.registrar_menu(ItemMenu("Só síndico", "contas:login", frozenset({Papel.SINDICO})))

    def test_menu_para_anonimo_e_vazio(self):
        self.assertEqual(painel.menu_para(AnonymousUser()), [])

    def test_menu_do_funcionario_nao_tem_item_do_sindico(self):
        rotulos = [i.rotulo for i in painel.menu_para(criar_usuario(Papel.FUNCIONARIO))]
        self.assertEqual(rotulos, ["Painel"])

    def test_menu_do_sindico_tem_os_dois(self):
        rotulos = [i.rotulo for i in painel.menu_para(criar_usuario(Papel.SINDICO))]
        self.assertEqual(rotulos, ["Painel", "Só síndico"])

    def test_menu_aparece_na_pagina(self):
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get("/")
        self.assertContains(resposta, '<a href="/">Painel</a>', html=True)
        self.assertNotContains(resposta, "Só síndico")


class TesteMenuRegistrado(TestCase):
    def test_painel_esta_no_menu_de_todos(self):
        for papel in Papel:
            with self.subTest(papel=papel):
                url_names = [i.url_name for i in painel.menu_para(criar_usuario(papel))]
                self.assertIn("dashboard:inicio", url_names)


@override_settings(ROOT_URLCONF="dashboard.urls_teste_erros")
class TestePaginasDeErro(TestCase):
    def setUp(self):
        self.client.force_login(criar_usuario(Papel.MORADOR))

    def test_url_inexistente_usa_404_proprio(self):
        resposta = self.client.get("/nao-existe/")
        self.assertEqual(resposta.status_code, 404)
        self.assertTemplateUsed(resposta, "404.html")
        self.assertContains(resposta, "Página não encontrada", status_code=404)

    def test_nao_encontrado_do_dominio_vira_404(self):
        resposta = self.client.get("/teste/404/")
        self.assertEqual(resposta.status_code, 404)
        self.assertTemplateUsed(resposta, "404.html")

    def test_permissao_negada_usa_403_proprio(self):
        resposta = self.client.get("/teste/403/")
        self.assertEqual(resposta.status_code, 403)
        self.assertTemplateUsed(resposta, "403.html")
        self.assertContains(resposta, "Acesso negado", status_code=403)

    def test_pagina_de_erro_mantem_menu_e_sair(self):
        resposta = self.client.get("/teste/403/")
        self.assertContains(resposta, "Sair", status_code=403)
        self.assertContains(resposta, "Voltar para o painel", status_code=403)


class TesteIntegracao1G(TestCase):
    """Fluxo completo com login real: entra, vê o painel e o menu, sai."""

    def test_fluxo_completo_por_papel(self):
        for papel in Papel:
            with self.subTest(papel=papel):
                usuario = criar_usuario(papel)
                resposta = self.client.post(
                    reverse("contas:login"),
                    {"username": usuario.username, "password": SENHA_TESTE},
                    follow=True,
                )
                self.assertEqual(resposta.redirect_chain[-1][0], reverse("dashboard:inicio"))
                self.assertContains(resposta, usuario.get_papel_display())
                self.assertContains(resposta, "Painel")

                resposta = self.client.post(reverse("contas:logout"), follow=True)
                self.assertEqual(resposta.redirect_chain[-1][0], reverse("contas:login"))
                self.assertNotContains(resposta, "Sair")

    def test_todo_item_de_menu_aponta_para_url_existente(self):
        for item in painel._menu.values():
            with self.subTest(url_name=item.url_name):
                reverse(item.url_name)


class TesteMenuAgrupado(TestCase):
    """O menu lateral mostra o título de cada seção uma vez, só para os itens visíveis."""

    def test_sindico_ve_as_secoes_do_menu(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.get(reverse("dashboard:inicio"))
        for secao in ("Condomínio", "Dia a dia", "Reservas"):
            self.assertContains(resposta, f">{secao}</div>", count=1)

    def test_funcionario_nao_ve_secao_sem_itens(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        resposta = self.client.get(reverse("dashboard:inicio"))
        self.assertContains(resposta, ">Dia a dia</div>")
        self.assertNotContains(resposta, ">Condomínio</div>")

    def test_secoes_seguem_a_ordem_do_registro(self):
        secoes = [item.secao for item in painel._menu.values()]
        vistas = [s for i, s in enumerate(secoes) if s and s not in secoes[:i]]
        for secao in vistas:
            posicoes = [i for i, s in enumerate(secoes) if s == secao]
            self.assertEqual(posicoes, list(range(posicoes[0], posicoes[-1] + 1)), secao)
