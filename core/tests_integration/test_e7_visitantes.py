from datetime import date

from django.test import TestCase
from django.urls import reverse

from contas.models import Usuario
from visitantes.models import AutorizacaoVisita, RegistroAcesso


class E7VisitantesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("popular_demo", verbosity=0)

    def test_autorizacao_entrada_saida_e_historico(self):
        morador = Usuario.objects.get(username="morador1.demo")
        funcionario = Usuario.objects.get(username="funcionario.demo")
        sindico = Usuario.objects.get(username="sindico.demo")
        self.client.force_login(morador)
        resposta = self.client.post(
            reverse("visitantes:autorizacao_nova"),
            {"nome_visitante": "E7 Visitante", "data_prevista": date.today()},
        )
        self.assertRedirects(resposta, reverse("visitantes:autorizacoes"))
        autorizacao = AutorizacaoVisita.objects.get(nome_visitante="E7 Visitante")

        self.client.force_login(funcionario)
        entrada = self.client.post(reverse("visitantes:entrada", args=[autorizacao.pk]))
        self.assertRedirects(entrada, reverse("visitantes:autorizacoes"))
        registro = RegistroAcesso.objects.get(autorizacao=autorizacao)
        segunda_entrada = self.client.post(reverse("visitantes:entrada", args=[autorizacao.pk]))
        self.assertEqual(segunda_entrada.status_code, 400)
        saida = self.client.post(reverse("visitantes:saida", args=[registro.pk]))
        self.assertRedirects(saida, reverse("visitantes:presentes"))
        segunda_saida = self.client.post(reverse("visitantes:saida", args=[registro.pk]))
        self.assertEqual(segunda_saida.status_code, 400)

        self.client.force_login(sindico)
        historico = self.client.get(reverse("visitantes:historico"))
        self.assertContains(historico, "E7 Visitante")
