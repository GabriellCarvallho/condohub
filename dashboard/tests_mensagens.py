"""Toda ação que grava algo termina com uma mensagem de confirmação na tela seguinte."""

from datetime import date

from django.test import TestCase
from django.urls import reverse

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from manutencao.models import ServicoManutencao
from ocorrencias.models import Ocorrencia
from visitantes.models import AutorizacaoVisita, RegistroAcesso
from visitantes.tests_unit.apoio import criar_apartamento


class TesteMensagensDeConfirmacao(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.morador = criar_usuario(Papel.MORADOR)
        self.apartamento = criar_apartamento("A", "101", morador=self.morador)

    def postar(self, usuario, url, dados):
        self.client.force_login(usuario)
        return self.client.post(url, dados, follow=True)

    def test_apartamento_cadastrado_e_atualizado(self):
        resposta = self.postar(
            self.sindico, reverse("condominio:apartamento_novo"), {"bloco": "B", "numero": "201"}
        )
        self.assertContains(resposta, "Apartamento B 201 cadastrado.")
        url = reverse("condominio:apartamento_editar", args=[self.apartamento.pk])
        resposta = self.postar(self.sindico, url, {"bloco": "A", "numero": "111"})
        self.assertContains(resposta, "Apartamento A 111 atualizado.")

    def test_ocorrencia_registrada_e_situacao_alterada(self):
        resposta = self.postar(
            self.morador, reverse("ocorrencias:nova"), {"titulo": "Vazamento", "descricao": "Teto."}
        )
        self.assertContains(resposta, "Ocorrência registrada.")
        ocorrencia = Ocorrencia.objects.get()
        resposta = self.postar(
            self.sindico,
            reverse("ocorrencias:detalhe", args=[ocorrencia.pk]),
            {"estado_esperado": ocorrencia.estado, "novo_estado": "RESOLVIDA"},
        )
        self.assertContains(resposta, "Situação alterada para Resolvida.")

    def test_servico_registrado_e_atualizado(self):
        dados = {"descricao": "Trocar filtro", "data": date.today(), "situacao": "PENDENTE"}
        resposta = self.postar(self.funcionario, reverse("manutencao:novo"), dados)
        self.assertContains(resposta, "Serviço registrado.")
        servico = ServicoManutencao.objects.get()
        url = reverse("manutencao:detalhe", args=[servico.pk])
        resposta = self.postar(self.funcionario, url, {**dados, "situacao": "CONCLUIDO"})
        self.assertContains(resposta, "Serviço atualizado.")

    def test_visitante_autorizado_entrada_e_saida(self):
        resposta = self.postar(
            self.morador,
            reverse("visitantes:autorizacao_nova"),
            {"nome_visitante": "João", "data_prevista": date.today()},
        )
        self.assertContains(resposta, "Visitante autorizado.")
        autorizacao = AutorizacaoVisita.objects.get()
        resposta = self.postar(
            self.funcionario, reverse("visitantes:entrada", args=[autorizacao.pk]), {}
        )
        self.assertContains(resposta, "Entrada registrada.")
        registro = RegistroAcesso.objects.get()
        resposta = self.postar(
            self.funcionario, reverse("visitantes:saida", args=[registro.pk]), {}
        )
        self.assertContains(resposta, "Saída registrada.")
