import threading
from datetime import date

from django.db import close_old_connections
from django.test import TransactionTestCase

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from visitantes.excecoes import EntradaJaAberta, SaidaSemEntrada
from visitantes.models import AutorizacaoVisita, RegistroAcesso
from visitantes.servicos import registrar_entrada, registrar_saida
from visitantes.tests_unit.apoio import criar_apartamento


class VisitantesConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.morador = criar_usuario(Papel.MORADOR)
        self.funcionarios = [criar_usuario(Papel.FUNCIONARIO) for _ in range(2)]
        apartamento = criar_apartamento("A", "101", morador=self.morador)
        self.autorizacao = AutorizacaoVisita.objects.create(
            nome_visitante="Concorrente",
            data_prevista=date.today(),
            apartamento=apartamento,
            autorizado_por=self.morador,
        )

    def _executar_em_duas_threads(self, func):
        barreira = threading.Barrier(2)
        resultados = []

        def worker(ator):
            close_old_connections()
            try:
                barreira.wait(timeout=10)
                resultados.append(("ok", func(ator)))
            except Exception as erro:  # noqa: BLE001 - assert the domain race result below
                resultados.append(("erro", erro))
            finally:
                close_old_connections()

        threads = [threading.Thread(target=worker, args=(ator,)) for ator in self.funcionarios]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        self.assertEqual(len(resultados), 2)
        return resultados

    def test_two_entries_leave_one_open_record(self):
        resultados = self._executar_em_duas_threads(
            lambda ator: registrar_entrada(ator, self.autorizacao.pk)
        )
        self.assertEqual([item[0] for item in resultados].count("ok"), 1)
        self.assertEqual(
            sum(isinstance(item[1], EntradaJaAberta) for item in resultados if item[0] == "erro"),
            1,
        )
        self.assertEqual(RegistroAcesso.objects.filter(autorizacao=self.autorizacao).count(), 1)

    def test_two_exits_leave_one_closed_record(self):
        registro = registrar_entrada(self.funcionarios[0], self.autorizacao.pk)
        resultados = self._executar_em_duas_threads(lambda ator: registrar_saida(ator, registro.pk))
        self.assertEqual([item[0] for item in resultados].count("ok"), 1)
        self.assertEqual(
            sum(isinstance(item[1], SaidaSemEntrada) for item in resultados if item[0] == "erro"),
            1,
        )
        self.assertIsNotNone(RegistroAcesso.objects.get(pk=registro.pk).saida_em)
