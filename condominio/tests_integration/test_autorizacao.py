"""Autorização de apartamentos conferindo a resposta E o banco — parte 2G (HU02.4, RAD §4.1).

Além do 403, cada teste confirma que nada foi gravado ou alterado no banco.
"""

from django.test import TestCase
from django.urls import reverse

from condominio.models import Apartamento
from contas.models import Papel
from core.testes.fabricas import criar_usuario


class TesteAutorizacaoApartamentos(TestCase):
    def test_morador_e_funcionario_nao_cadastram(self):
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                resposta = self.client.post(
                    reverse("condominio:apartamento_novo"), {"bloco": "A", "numero": "101"}
                )
                self.assertEqual(resposta.status_code, 403)
                self.assertFalse(Apartamento.objects.exists())

    def test_morador_e_funcionario_nao_alteram(self):
        apto = Apartamento.objects.create(bloco="A", numero="101")
        url = reverse("condominio:apartamento_editar", args=[apto.pk])
        for papel in (Papel.MORADOR, Papel.FUNCIONARIO):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                resposta = self.client.post(url, {"bloco": "Z", "numero": "999"})
                self.assertEqual(resposta.status_code, 403)
                apto.refresh_from_db()
                self.assertEqual((apto.bloco, apto.numero), ("A", "101"))

    def test_anonimo_vai_para_o_login_e_nada_e_gravado(self):
        resposta = self.client.post(reverse("condominio:apartamento_novo"), {"numero": "1"})
        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(Apartamento.objects.exists())

    def test_duplicado_pela_tela_mostra_mensagem_e_nao_grava(self):
        Apartamento.objects.create(bloco="A", numero="101")
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.post(
            reverse("condominio:apartamento_novo"), {"bloco": "a", "numero": "101"}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Já existe o apartamento A 101.")
        self.assertEqual(Apartamento.objects.count(), 1)
