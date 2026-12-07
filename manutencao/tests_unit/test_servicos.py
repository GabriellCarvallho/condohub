from datetime import date

from django.test import TestCase

from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario
from manutencao.models import ServicoManutencao, SituacaoServico
from manutencao.servicos import (
    atualizar_servico,
    listar_servicos,
    obter_servico,
    registrar_servico,
)


class ManutencaoServiceUnitTests(TestCase):
    def setUp(self):
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.outro_funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.sindico = criar_usuario(Papel.SINDICO)
        self.morador = criar_usuario(Papel.MORADOR)

    def test_registrar_define_responsavel_e_situacao(self):
        servico = registrar_servico(self.funcionario, "Trocar lâmpada", date(2026, 12, 6))

        self.assertEqual(servico.responsavel, self.funcionario)
        self.assertEqual(servico.situacao, SituacaoServico.PENDENTE)

    def test_registrar_recusa_descricao_e_situacao_invalidas(self):
        with self.assertRaises(DadosInvalidos) as contexto:
            registrar_servico(self.funcionario, "", date.today())
        self.assertIn("descricao", contexto.exception.erros)

        with self.assertRaises(DadosInvalidos) as contexto:
            registrar_servico(self.funcionario, "Serviço", date.today(), "INVALIDA")
        self.assertIn("situacao", contexto.exception.erros)
        self.assertEqual(ServicoManutencao.objects.count(), 0)

    def test_registrar_exige_funcionario(self):
        for usuario in (self.morador, self.sindico):
            with self.subTest(papel=usuario.papel):
                with self.assertRaises(PermissaoNegada):
                    registrar_servico(usuario, "Serviço", date.today())

    def test_atualizar_permite_qualquer_funcionario(self):
        servico = registrar_servico(self.funcionario, "Inicial", date.today())

        atualizado = atualizar_servico(
            self.outro_funcionario,
            servico.pk,
            descricao="Atualizado",
            data=date(2026, 12, 7),
            situacao=SituacaoServico.CONCLUIDO,
        )
        self.assertEqual(atualizado.descricao, "Atualizado")
        self.assertEqual(atualizado.situacao, SituacaoServico.CONCLUIDO)

    def test_atualizar_valida_e_trata_inexistente(self):
        with self.assertRaises(NaoEncontrado):
            atualizar_servico(self.funcionario, 9999, descricao="x")
        servico = registrar_servico(self.funcionario, "Inicial", date.today())
        with self.assertRaises(DadosInvalidos):
            atualizar_servico(self.funcionario, servico.pk, descricao="", situacao="INVALIDA")

    def test_listar_filtra_situacao_valida_e_ignora_invalida(self):
        pendente = registrar_servico(self.funcionario, "Pendente", date(2026, 12, 5))
        concluido = registrar_servico(
            self.funcionario,
            "Concluído",
            date(2026, 12, 6),
            SituacaoServico.CONCLUIDO,
        )

        self.assertEqual(
            list(listar_servicos(self.sindico, SituacaoServico.CONCLUIDO)), [concluido]
        )
        self.assertEqual(list(listar_servicos(self.funcionario, "XYZ")), [concluido, pendente])
        with self.assertRaises(PermissaoNegada):
            listar_servicos(self.morador)

    def test_obter_exige_papel_e_encontra_servico(self):
        servico = registrar_servico(self.funcionario, "Serviço", date.today())

        self.assertEqual(obter_servico(self.sindico, servico.pk), servico)
        with self.assertRaises(PermissaoNegada):
            obter_servico(self.morador, servico.pk)
        with self.assertRaises(NaoEncontrado):
            obter_servico(self.funcionario, 9999)
