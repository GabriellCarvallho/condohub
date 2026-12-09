from django.test import TestCase
from django.urls import reverse

from contas.models import Usuario
from core.management.commands.popular_demo import SENHA_DEMO
from ocorrencias.models import EstadoOcorrencia, Ocorrencia


class E5OcorrenciasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("popular_demo", verbosity=0)

    def setUp(self):
        self.morador1 = Usuario.objects.get(username="morador1.demo")
        self.morador2 = Usuario.objects.get(username="morador2.demo")
        self.sindico = Usuario.objects.get(username="sindico.demo")

    def test_moradores_veem_apenas_as_proprias_e_sindico_muda_estado(self):
        self.client.force_login(self.morador1)
        self.assertTrue(self.morador1.check_password(SENHA_DEMO))
        self.client.post(
            reverse("ocorrencias:nova"),
            {"titulo": "E5 ocorrência do morador 1", "descricao": "Descrição 1"},
        )
        ocorrencia1 = Ocorrencia.objects.get(titulo="E5 ocorrência do morador 1")

        self.client.force_login(self.morador2)
        self.client.post(
            reverse("ocorrencias:nova"),
            {"titulo": "E5 ocorrência do morador 2", "descricao": "Descrição 2"},
        )
        ocorrencia2 = Ocorrencia.objects.get(titulo="E5 ocorrência do morador 2")
        resposta = self.client.get(reverse("ocorrencias:lista"))
        self.assertContains(resposta, "E5 ocorrência do morador 2")
        self.assertNotContains(resposta, "E5 ocorrência do morador 1")
        self.assertEqual(
            self.client.get(reverse("ocorrencias:detalhe", args=[ocorrencia1.pk])).status_code,
            404,
        )

        self.client.force_login(self.sindico)
        resposta = self.client.post(
            reverse("ocorrencias:detalhe", args=[ocorrencia1.pk]),
            {
                "estado_esperado": EstadoOcorrencia.ABERTA,
                "novo_estado": EstadoOcorrencia.EM_ANDAMENTO,
            },
        )
        self.assertRedirects(resposta, reverse("ocorrencias:detalhe", args=[ocorrencia1.pk]))
        self.assertEqual(
            Ocorrencia.objects.get(pk=ocorrencia1.pk).estado,
            EstadoOcorrencia.EM_ANDAMENTO,
        )
        self.assertEqual(ocorrencia2.autor_id, self.morador2.pk)
