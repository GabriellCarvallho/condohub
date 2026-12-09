"""Testes de integração das telas de moradores e "Meu cadastro" — parte 2G (HU01)."""

from unittest import mock

from django.test import TestCase
from django.urls import reverse

from condominio.models import Apartamento, Morador
from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos
from core.testes.contratos import ContratoAcesso
from core.testes.fabricas import criar_usuario
from core.testes.matriz_acesso import MATRIZ

SENHA = "Condominio#2026"


def criar_morador(apartamento, **campos):
    return Morador.objects.create(
        usuario=criar_usuario(Papel.MORADOR, **campos), apartamento=apartamento
    )


class TesteAcessoMoradores(ContratoAcesso, TestCase):
    url_name = "condominio:moradores"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoMoradorNovo(ContratoAcesso, TestCase):
    url_name = "condominio:morador_novo"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoMoradorEditar(ContratoAcesso, TestCase):
    url_name = "condominio:morador_editar"
    papeis_permitidos = {Papel.SINDICO}

    def setUp(self):
        self.url_kwargs = {"morador_id": criar_morador(Apartamento.objects.create(numero="1")).pk}


class TesteAcessoMeuCadastro(ContratoAcesso, TestCase):
    url_name = "condominio:meu_cadastro"
    papeis_permitidos = MATRIZ[url_name]


def dados_morador(apartamento, **mudancas):
    dados = {
        "nome": "Ana Lima",
        "email": "ana@exemplo.com",
        "telefone": "",
        "apartamento": apartamento.pk,
        "username": "ana",
        "senha_inicial": SENHA,
    }
    dados.update(mudancas)
    return dados


class TesteAutorizacaoConfereBanco(TestCase):
    """HU01.4: só o síndico cadastra moradores — confere a resposta E o banco."""

    def setUp(self):
        self.apto = Apartamento.objects.create(bloco="A", numero="101")

    def test_morador_e_funcionario_nao_cadastram(self):
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                resposta = self.client.post(
                    reverse("condominio:morador_novo"), dados_morador(self.apto)
                )
                self.assertEqual(resposta.status_code, 403)
                self.assertFalse(Usuario.objects.filter(username="ana").exists())
                self.assertFalse(Morador.objects.exists())

    def test_morador_nao_troca_o_apartamento_de_outro(self):
        alvo = criar_morador(self.apto, first_name="Bruno")
        outro = Apartamento.objects.create(numero="9")
        self.client.force_login(criar_usuario(Papel.MORADOR))
        url = reverse("condominio:morador_editar", args=[alvo.pk])
        dados = dados_morador(outro, nome="Invasor")
        self.assertEqual(self.client.post(url, dados).status_code, 403)
        alvo.refresh_from_db()
        alvo.usuario.refresh_from_db()
        self.assertEqual((alvo.apartamento, alvo.usuario.first_name), (self.apto, "Bruno"))


class TesteTelasMoradores(TestCase):
    def setUp(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        self.apto = Apartamento.objects.create(bloco="A", numero="101")

    def test_caminho_que_funciona_cadastra_conta_e_vinculo(self):
        resposta = self.client.post(
            reverse("condominio:morador_novo"), dados_morador(self.apto), follow=True
        )
        self.assertRedirects(resposta, reverse("condominio:moradores"))
        self.assertContains(resposta, "Morador Ana Lima cadastrado.")
        morador = Morador.objects.get(usuario__username="ana")
        self.assertEqual(morador.apartamento, self.apto)

    def test_recusa_apartamento_inexistente_com_mensagem_e_sem_gravar(self):
        resposta = self.client.post(
            reverse("condominio:morador_novo"), {**dados_morador(self.apto), "apartamento": 9999}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Apartamento não cadastrado.")
        self.assertFalse(Usuario.objects.filter(username="ana").exists())

    def test_senha_fraca_aparece_no_campo_de_senha(self):
        resposta = self.client.post(
            reverse("condominio:morador_novo"), dados_morador(self.apto, senha_inicial="123")
        )
        self.assertTrue(resposta.context["form"].errors.get("senha_inicial"))
        self.assertFalse(Usuario.objects.filter(username="ana").exists())

    def test_username_repetido(self):
        self.client.post(reverse("condominio:morador_novo"), dados_morador(self.apto))
        resposta = self.client.post(reverse("condominio:morador_novo"), dados_morador(self.apto))
        self.assertContains(resposta, "Já existe.")
        self.assertEqual(Morador.objects.count(), 1)

    def test_editar(self):
        morador = criar_morador(
            self.apto, first_name="Ana", email="ana@exemplo.com", telefone="9999-0000"
        )
        url = reverse("condominio:morador_editar", args=[morador.pk])
        resposta_inicial = self.client.get(url)
        self.assertContains(resposta_inicial, "Editar morador")
        self.assertContains(resposta_inicial, 'value="Ana"')
        self.assertContains(resposta_inicial, 'value="ana@exemplo.com"')
        self.assertContains(resposta_inicial, 'value="9999-0000"')
        resposta = self.client.post(url, dados_morador(self.apto, nome="Ana Souza"), follow=True)
        self.assertContains(resposta, "atualizado.")
        morador.usuario.refresh_from_db()
        self.assertEqual(morador.usuario.first_name, "Ana Souza")

    def test_erro_do_servico_na_edicao_volta_ao_formulario(self):
        morador = criar_morador(self.apto)
        url = reverse("condominio:morador_editar", args=[morador.pk])
        with mock.patch(
            "condominio.views.atualizar_morador",
            side_effect=DadosInvalidos({"nome": "Recusado."}),
        ):
            resposta = self.client.post(url, dados_morador(self.apto))
        self.assertContains(resposta, "Recusado.")

    def test_editar_inexistente_da_404(self):
        url = reverse("condominio:morador_editar", args=[9999])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_contato_na_lista_e_texto_e_so_editar_e_link(self):
        criar_morador(self.apto, first_name="Ana", email="ana@exemplo.com")
        resposta = self.client.get(reverse("condominio:moradores"))
        self.assertContains(resposta, "ana@exemplo.com")
        self.assertNotContains(resposta, "mailto:")
        self.assertContains(resposta, ">Editar</a>", count=1)

    def test_lista_e_filtro_por_apartamento(self):
        criar_morador(self.apto, first_name="Ana")
        outro = Apartamento.objects.create(numero="9")
        criar_morador(outro, first_name="Bruno")
        url = reverse("condominio:moradores")
        self.assertContains(self.client.get(url), "Bruno")
        resposta = self.client.get(url, {"apartamento": outro.pk})
        self.assertNotContains(resposta, ">Ana<")
        self.assertContains(resposta, "Bruno")
        self.assertContains(self.client.get(url, {"apartamento": "x"}), ">Ana<")

    def test_lista_vazia(self):
        self.assertContains(self.client.get(reverse("condominio:moradores")), "Nenhum morador")


class TesteMeuCadastro(TestCase):
    def test_mostra_os_proprios_dados(self):
        morador = criar_morador(
            Apartamento.objects.create(bloco="C", numero="3"), first_name="Ana", email="a@x.com"
        )
        self.client.force_login(morador.usuario)
        resposta = self.client.get(reverse("condominio:meu_cadastro"))
        self.assertContains(resposta, "C 3")
        self.assertContains(resposta, "a@x.com")

    def test_nao_mostra_dados_de_outro_morador(self):
        criar_morador(Apartamento.objects.create(numero="1"), first_name="Outra Pessoa")
        eu = criar_morador(Apartamento.objects.create(numero="2"), first_name="Eu")
        self.client.force_login(eu.usuario)
        self.assertNotContains(self.client.get(reverse("condominio:meu_cadastro")), "Outra Pessoa")

    def test_sem_vinculo_mostra_aviso(self):
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get(reverse("condominio:meu_cadastro"))
        self.assertContains(resposta, "ainda não está vinculada")
