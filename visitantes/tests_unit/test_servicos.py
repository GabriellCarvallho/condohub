from datetime import date, datetime, time, timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from contas.models import Papel
from core.excecoes import NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario
from visitantes.excecoes import (
    AutorizacaoInvalida,
    EntradaJaAberta,
    EntradaNaoPermitida,
    SaidaSemEntrada,
)
from visitantes.models import AutorizacaoVisita, RegistroAcesso
from visitantes.servicos import (
    autorizar_visitante,
    historico_acessos,
    listar_autorizacoes,
    registrar_entrada,
    registrar_saida,
    visitantes_presentes,
)
from visitantes.tests_unit.apoio import criar_apartamento


class VisitantesServiceTests(TestCase):
    def setUp(self):
        self.morador = criar_usuario(Papel.MORADOR)
        self.outro_morador = criar_usuario(Papel.MORADOR)
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.sindico = criar_usuario(Papel.SINDICO)
        self.apartamento = criar_apartamento("A", "101", morador=self.morador)
        self.outro_apartamento = criar_apartamento("B", "202")
        self.agora = timezone.make_aware(datetime(2026, 12, 8, 10, 0))

    @patch("visitantes.servicos.apartamento_do_morador")
    def test_authorization_uses_server_apartment_and_normalizes_name(self, mock_apartamento):
        mock_apartamento.return_value = self.apartamento
        autorizacao = autorizar_visitante(
            self.morador, "  Visitante  ", self.agora.date(), self.agora
        )
        self.assertEqual(autorizacao.nome_visitante, "Visitante")
        self.assertEqual(autorizacao.apartamento, self.apartamento)
        mock_apartamento.assert_called_once_with(self.morador)

    @patch("visitantes.servicos.apartamento_do_morador")
    def test_authorization_errors_do_not_save(self, mock_apartamento):
        mock_apartamento.return_value = self.apartamento
        with self.assertRaises(AutorizacaoInvalida):
            autorizar_visitante(self.morador, "", self.agora.date(), self.agora)
        with self.assertRaises(AutorizacaoInvalida):
            autorizar_visitante(
                self.morador,
                "Visitante",
                self.agora.date() - timedelta(days=1),
                self.agora,
            )
        self.assertEqual(AutorizacaoVisita.objects.count(), 0)
        mock_apartamento.assert_not_called()

    @patch("visitantes.servicos.apartamento_do_morador")
    def test_authorization_propagates_missing_apartment(self, mock_apartamento):
        mock_apartamento.side_effect = NaoEncontrado({"apartamento": "ausente"})
        with self.assertRaises(NaoEncontrado):
            autorizar_visitante(self.morador, "Visitante", self.agora.date(), self.agora)
        self.assertEqual(AutorizacaoVisita.objects.count(), 0)

    def test_authorization_requires_resident(self):
        with self.assertRaises(PermissaoNegada):
            autorizar_visitante(self.funcionario, "Visitante", self.agora.date(), self.agora)

    @patch("visitantes.servicos.apartamento_do_morador")
    def test_lists_by_role_and_date(self, mock_apartamento):
        mock_apartamento.side_effect = [self.apartamento, self.outro_apartamento]
        first = autorizar_visitante(self.morador, "Zeta", self.agora.date(), self.agora)
        second = autorizar_visitante(
            self.outro_morador,
            "Alpha",
            self.agora.date() + timedelta(days=1),
            self.agora,
        )
        self.assertEqual(listar_autorizacoes(self.morador).count(), 1)
        self.assertEqual(listar_autorizacoes(self.morador).first(), first)
        self.assertEqual(listar_autorizacoes(self.sindico).count(), 2)
        self.assertEqual(list(listar_autorizacoes(self.sindico, second.data_prevista)), [second])

    def _autorizacao(self, data=None):
        return AutorizacaoVisita.objects.create(
            nome_visitante="Visitante",
            data_prevista=data or self.agora.date(),
            apartamento=self.apartamento,
            autorizado_por=self.morador,
        )

    def test_entry_validates_date_and_duplicate_open_entry(self):
        autorizacao = self._autorizacao()
        registro = registrar_entrada(self.funcionario, autorizacao.pk, self.agora)
        self.assertEqual(registro.entrada_em, self.agora)
        with self.assertRaises(EntradaJaAberta):
            registrar_entrada(self.funcionario, autorizacao.pk, self.agora)
        with self.assertRaises(EntradaNaoPermitida):
            registrar_entrada(
                self.funcionario,
                self._autorizacao(self.agora.date() + timedelta(days=1)).pk,
                self.agora,
            )
        with self.assertRaises(NaoEncontrado):
            registrar_entrada(self.funcionario, 99999, self.agora)

    def test_entry_exit_and_reentry_on_same_day(self):
        autorizacao = self._autorizacao()
        first = registrar_entrada(self.funcionario, autorizacao.pk, self.agora)
        saida = registrar_saida(self.funcionario, first.pk, self.agora + timedelta(hours=2))
        self.assertEqual(saida.saida_por, self.funcionario)
        second = registrar_entrada(
            self.funcionario, autorizacao.pk, self.agora + timedelta(hours=3)
        )
        self.assertNotEqual(first.pk, second.pk)
        with self.assertRaises(SaidaSemEntrada):
            registrar_saida(self.funcionario, first.pk, self.agora + timedelta(hours=4))
        with self.assertRaises(NaoEncontrado):
            registrar_saida(self.funcionario, 99999, self.agora)

    def test_entry_and_history_permissions(self):
        autorizacao = self._autorizacao()
        registro = registrar_entrada(self.funcionario, autorizacao.pk, self.agora)
        self.assertEqual(list(visitantes_presentes(self.sindico)), [registro])
        self.assertEqual(list(historico_acessos(self.funcionario)), [registro])
        with self.assertRaises(PermissaoNegada):
            registrar_entrada(self.morador, autorizacao.pk, self.agora)
        with self.assertRaises(PermissaoNegada):
            registrar_saida(self.morador, registro.pk, self.agora)
        with self.assertRaises(PermissaoNegada):
            historico_acessos(self.morador)
        with self.assertRaises(PermissaoNegada):
            visitantes_presentes(self.morador)

    def test_history_filters_by_inclusive_dates_and_presentes_excludes_closed(self):
        old = self._autorizacao(self.agora.date() - timedelta(days=2))
        current = self._autorizacao(self.agora.date())
        old_record = RegistroAcesso.objects.create(
            autorizacao=old,
            entrada_em=self.agora - timedelta(days=2),
            saida_em=self.agora - timedelta(days=1),
            entrada_por=self.funcionario,
            saida_por=self.funcionario,
        )
        current_record = RegistroAcesso.objects.create(
            autorizacao=current, entrada_em=self.agora, entrada_por=self.funcionario
        )
        self.assertEqual(
            list(historico_acessos(self.sindico, inicio=self.agora.date(), fim=self.agora.date())),
            [current_record],
        )
        self.assertEqual(list(visitantes_presentes(self.funcionario)), [current_record])
        self.assertIn(old_record, historico_acessos(self.sindico))

    def test_localtime_is_used_for_date_boundary(self):
        autorizacao = self._autorizacao(date(2026, 12, 8))
        late = timezone.make_aware(datetime.combine(date(2026, 12, 8), time(23, 59)))
        registro = registrar_entrada(self.funcionario, autorizacao.pk, late)
        registrar_saida(
            self.funcionario,
            registro.pk,
            timezone.make_aware(datetime(2026, 12, 9, 0, 1)),
        )
        with self.assertRaises(EntradaNaoPermitida):
            registrar_entrada(
                self.funcionario,
                autorizacao.pk,
                timezone.make_aware(datetime(2026, 12, 9, 0, 1)),
            )
