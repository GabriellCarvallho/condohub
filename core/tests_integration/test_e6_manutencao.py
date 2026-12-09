from datetime import date

from django.test import TestCase
from django.urls import reverse

from contas.models import Usuario
from core.management.commands.popular_demo import SENHA_DEMO
from manutencao.models import ServicoManutencao, SituacaoServico


class E6ManutencaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("popular_demo", verbosity=0)

    def test_funcionario_registra_tres_e_sindico_filtra_concluido(self):
        funcionario = Usuario.objects.get(username="funcionario.demo")
        sindico = Usuario.objects.get(username="sindico.demo")
        self.assertTrue(funcionario.check_password(SENHA_DEMO))
        self.client.force_login(funcionario)
        descricoes = ["E6 serviço pendente 1", "E6 serviço em andamento", "E6 serviço concluído"]
        situacoes = [
            SituacaoServico.PENDENTE,
            SituacaoServico.EM_ANDAMENTO,
            SituacaoServico.CONCLUIDO,
        ]
        for descricao, situacao in zip(descricoes, situacoes, strict=False):
            resposta = self.client.post(
                reverse("manutencao:novo"),
                {"descricao": descricao, "data": date.today(), "situacao": situacao},
            )
            self.assertRedirects(resposta, reverse("manutencao:lista"))

        concluido = ServicoManutencao.objects.get(descricao=descricoes[-1])
        self.client.force_login(sindico)
        resposta = self.client.get(
            reverse("manutencao:lista"), {"situacao": SituacaoServico.CONCLUIDO}
        )
        self.assertContains(resposta, descricoes[-1])
        self.assertNotContains(resposta, descricoes[0])
        detalhe = self.client.get(reverse("manutencao:detalhe", args=[concluido.pk]))
        self.assertEqual(detalhe.status_code, 200)
        self.assertContains(detalhe, descricoes[-1])
