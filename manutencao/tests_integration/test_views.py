from datetime import date

from django.test import TestCase
from django.urls import reverse

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from manutencao.models import ServicoManutencao, SituacaoServico
from manutencao.servicos import registrar_servico


class ManutencaoViewIntegrationTests(TestCase):
    def setUp(self):
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.outro_funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.sindico = criar_usuario(Papel.SINDICO)
        self.morador = criar_usuario(Papel.MORADOR)

    def test_funcionario_registers_service_and_responsible_is_logged_user(self):
        self.client.force_login(self.funcionario)
        response = self.client.post(
            reverse("manutencao:novo"),
            {"descricao": "Consertar elevador", "data": "2026-12-06", "situacao": "PENDENTE"},
        )

        self.assertRedirects(response, reverse("manutencao:lista"))
        servico = ServicoManutencao.objects.get()
        self.assertEqual(servico.responsavel, self.funcionario)

    def test_empty_description_is_rejected(self):
        self.client.force_login(self.funcionario)
        response = self.client.post(
            reverse("manutencao:novo"),
            {"descricao": "", "data": "2026-12-06", "situacao": "PENDENTE"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Este campo é obrigatório.")
        self.assertEqual(ServicoManutencao.objects.count(), 0)

    def test_morador_cannot_register_service(self):
        self.client.force_login(self.morador)
        response = self.client.post(
            reverse("manutencao:novo"),
            {"descricao": "x", "data": "2026-12-06", "situacao": "PENDENTE"},
        )
        self.assertEqual(response.status_code, 403)

    def test_filter_and_invalid_filter(self):
        pendente = registrar_servico(self.funcionario, "Limpar as calhas", date(2026, 12, 5))
        concluido = registrar_servico(
            self.funcionario, "Pintar a garagem", date(2026, 12, 6), SituacaoServico.CONCLUIDO
        )
        self.client.force_login(self.sindico)

        response = self.client.get(reverse("manutencao:lista"), {"situacao": "CONCLUIDO"})
        self.assertContains(response, concluido.descricao)
        self.assertNotContains(response, pendente.descricao)
        response = self.client.get(reverse("manutencao:lista"), {"situacao": "XYZ"})
        self.assertContains(response, pendente.descricao)
        self.assertContains(response, concluido.descricao)

    def test_sindico_sees_details_and_funcionario_updates(self):
        servico = registrar_servico(self.funcionario, "Inicial", date(2026, 12, 6))
        self.client.force_login(self.sindico)
        self.assertContains(
            self.client.get(reverse("manutencao:detalhe", args=[servico.pk])), "Inicial"
        )

        self.client.force_login(self.outro_funcionario)
        response = self.client.post(
            reverse("manutencao:detalhe", args=[servico.pk]),
            {"descricao": "Atualizado", "data": "2026-12-07", "situacao": "EM_ANDAMENTO"},
        )
        self.assertRedirects(response, reverse("manutencao:detalhe", args=[servico.pk]))
        servico.refresh_from_db()
        self.assertEqual(servico.situacao, SituacaoServico.EM_ANDAMENTO)
