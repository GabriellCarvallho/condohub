"""Testes de integração das telas de áreas comuns — parte 3G."""

from django.test import TestCase
from django.urls import reverse

from contas.models import Papel
from core.testes.contratos import ContratoAcesso
from core.testes.fabricas import criar_usuario
from core.testes.matriz_acesso import MATRIZ
from reservas.models import AreaComum


class TesteAcessoAreas(ContratoAcesso, TestCase):
    url_name = "reservas:areas"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoAreaNova(ContratoAcesso, TestCase):
    url_name = "reservas:area_nova"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoAreaEditar(ContratoAcesso, TestCase):
    url_name = "reservas:area_editar"
    papeis_permitidos = {Papel.SINDICO}

    def setUp(self):
        self.url_kwargs = {"pk": AreaComum.objects.create(nome="Quadra").pk}


class TesteAutorizacaoConfereBanco(TestCase):
    """Só o síndico gerencia áreas — confere a resposta E o banco."""

    def test_morador_e_funcionario_nao_cadastram(self):
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                resposta = self.client.post(reverse("reservas:area_nova"), {"nome": "Piscina"})
                self.assertEqual(resposta.status_code, 403)
                self.assertFalse(AreaComum.objects.exists())

    def test_morador_nao_desativa_area(self):
        area = AreaComum.objects.create(nome="Piscina")
        self.client.force_login(criar_usuario(Papel.MORADOR))
        url = reverse("reservas:area_editar", args=[area.pk])
        self.assertEqual(self.client.post(url, {"nome": "Piscina", "ativa": ""}).status_code, 403)
        area.refresh_from_db()
        self.assertTrue(area.ativa)


class TesteTelasAreas(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.client.force_login(self.sindico)

    def test_caminho_que_funciona_cadastra_e_edita(self):
        resposta = self.client.post(reverse("reservas:area_nova"), {"nome": "Piscina"}, follow=True)
        self.assertContains(resposta, "Área “Piscina” cadastrada.")
        area = AreaComum.objects.get(nome="Piscina")
        url = reverse("reservas:area_editar", args=[area.pk])
        self.assertContains(self.client.get(url), 'value="Piscina"')
        self.client.post(url, {"nome": "Piscina adulto", "descricao": "", "ativa": ""})
        area.refresh_from_db()
        self.assertEqual((area.nome, area.ativa), ("Piscina adulto", False))

    def test_nome_repetido_mostra_erro_e_nao_grava(self):
        AreaComum.objects.create(nome="Salão de festas")
        resposta = self.client.post(reverse("reservas:area_nova"), {"nome": "SALÃO DE FESTAS"})
        self.assertContains(resposta, "Já existe uma área com esse nome.")
        self.assertEqual(AreaComum.objects.count(), 1)
        quadra = AreaComum.objects.create(nome="Quadra")
        url = reverse("reservas:area_editar", args=[quadra.pk])
        self.assertContains(self.client.post(url, {"nome": "Salão de festas"}), "Já existe")

    def test_editar_inexistente_da_404(self):
        url = reverse("reservas:area_editar", args=[9999])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_lista_por_papel(self):
        AreaComum.objects.create(nome="Salão de festas")
        AreaComum.objects.create(nome="Antiga", ativa=False)
        resposta = self.client.get(reverse("reservas:areas"))
        self.assertContains(resposta, "Antiga")
        self.assertContains(resposta, "Desativada")
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get(reverse("reservas:areas"))
        self.assertContains(resposta, "Salão de festas")
        self.assertNotContains(resposta, "Antiga")

    def test_lista_vazia(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        self.assertContains(self.client.get(reverse("reservas:areas")), "Nenhuma área comum")


class TesteRotuloOpcional(TestCase):
    def test_descricao_marcada_como_opcional_uma_vez(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.get(reverse("reservas:area_nova"))
        self.assertContains(resposta, "(opcional)", count=1)

    def test_caixa_aceita_reservas_tem_rotulo_ao_lado_sem_opcional(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        area = AreaComum.objects.create(nome="Quadra")
        resposta = self.client.get(reverse("reservas:area_editar", kwargs={"pk": area.pk}))
        self.assertContains(resposta, 'class="campo campo-marcar"')
        self.assertContains(resposta, "(opcional)", count=1)
