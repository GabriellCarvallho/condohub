from django.test import TestCase
from django.urls import reverse

from condominio.models import Apartamento
from contas.models import Papel
from core.testes.contratos import ContratoAcesso
from core.testes.fabricas import criar_usuario
from core.testes.matriz_acesso import MATRIZ


class TesteAcessoApartamentos(ContratoAcesso, TestCase):
    url_name = "condominio:apartamentos"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoApartamentoNovo(ContratoAcesso, TestCase):
    url_name = "condominio:apartamento_novo"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoApartamentoNovoPorPost(ContratoAcesso, TestCase):
    """POST direto na URL também é barrado (HU01/HU02)."""

    url_name = "condominio:apartamento_novo"
    papeis_permitidos = MATRIZ[url_name]
    metodo = "post"
    dados = {"bloco": "A", "numero": "101"}
    status_permitido = 302


class TesteViewsApartamento(TestCase):
    def setUp(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))

    def test_cadastro_valido_redireciona_para_lista(self):
        resposta = self.client.post(
            reverse("condominio:apartamento_novo"), {"bloco": "a", "numero": "101"}
        )
        self.assertRedirects(resposta, reverse("condominio:apartamentos"))
        self.assertTrue(Apartamento.objects.filter(bloco="A", numero="101").exists())

    def test_duplicado_mostra_erro_no_formulario(self):
        Apartamento.objects.create(bloco="A", numero="101")
        resposta = self.client.post(
            reverse("condominio:apartamento_novo"), {"bloco": "A", "numero": "101"}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Já existe o apartamento A 101.")
        self.assertEqual(Apartamento.objects.count(), 1)

    def test_lista_mostra_apartamentos(self):
        Apartamento.objects.create(bloco="B", numero="202")
        self.assertContains(self.client.get(reverse("condominio:apartamentos")), "202")

    def test_editar(self):
        apto = Apartamento.objects.create(bloco="A", numero="101")
        url = reverse("condominio:apartamento_editar", args=[apto.id])
        self.assertContains(self.client.get(url), 'value="101"')
        resposta = self.client.post(url, {"bloco": "A", "numero": "102"})
        self.assertRedirects(resposta, reverse("condominio:apartamentos"))
        apto.refresh_from_db()
        self.assertEqual(apto.numero, "102")

    def test_editar_para_duplicado_mostra_erro(self):
        Apartamento.objects.create(bloco="A", numero="101")
        apto = Apartamento.objects.create(bloco="A", numero="102")
        url = reverse("condominio:apartamento_editar", args=[apto.id])
        resposta = self.client.post(url, {"bloco": "A", "numero": "101"})
        self.assertContains(resposta, "Já existe o apartamento A 101.")

    def test_editar_inexistente_da_404(self):
        url = reverse("condominio:apartamento_editar", args=[9999])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_editar_so_sindico(self):
        apto = Apartamento.objects.create(numero="101")
        self.client.force_login(criar_usuario(Papel.MORADOR))
        url = reverse("condominio:apartamento_editar", args=[apto.id])
        self.assertEqual(self.client.post(url, {"numero": "999"}).status_code, 403)
