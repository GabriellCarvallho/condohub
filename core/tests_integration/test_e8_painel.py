from django.test import TestCase
from django.urls import reverse

from contas.models import Usuario


class E8PainelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("popular_demo", verbosity=0)

    def test_cada_papel_ve_os_indicadores_operacionais(self):
        cenarios = {
            "sindico.demo": ["Ocorrências abertas", "Serviços pendentes", "Visitantes"],
            "funcionario.demo": [
                "Ocorrências abertas",
                "Serviços pendentes",
                "Visitantes",
            ],
            "morador1.demo": ["Minhas ocorrências", "Minhas autorizações"],
        }
        for username, indicadores in cenarios.items():
            with self.subTest(username=username):
                self.client.force_login(Usuario.objects.get(username=username))
                resposta = self.client.get(reverse("dashboard:inicio"))
                self.assertEqual(resposta.status_code, 200)
                for indicador in indicadores:
                    self.assertContains(resposta, indicador)
