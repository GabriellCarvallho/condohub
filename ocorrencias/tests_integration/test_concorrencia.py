from threading import Barrier, Thread

from django.db import close_old_connections
from django.test import TransactionTestCase

from contas.models import Papel
from core.excecoes import DadosInvalidos
from core.testes.fabricas import criar_usuario
from ocorrencias.models import EstadoOcorrencia
from ocorrencias.servicos import alterar_estado, registrar_ocorrencia


class OcorrenciasConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def test_only_one_sindico_wins_compare_and_set(self):
        morador = criar_usuario(Papel.MORADOR)
        sindico = criar_usuario(Papel.SINDICO)
        ocorrencia = registrar_ocorrencia(morador, "Concorrência", "Descrição")
        barreira = Barrier(2)
        resultados = []

        def atualizar():
            close_old_connections()
            try:
                barreira.wait(timeout=10)
                resultado = alterar_estado(
                    sindico,
                    ocorrencia.pk,
                    EstadoOcorrencia.EM_ANDAMENTO,
                    EstadoOcorrencia.ABERTA,
                )
                resultados.append(("ok", resultado.estado))
            except DadosInvalidos as erro:
                resultados.append(("erro", erro.erros))
            finally:
                close_old_connections()

        threads = [Thread(target=atualizar) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertEqual(len(resultados), 2)
        self.assertEqual([resultado[0] for resultado in resultados].count("ok"), 1)
        self.assertEqual([resultado[0] for resultado in resultados].count("erro"), 1)
