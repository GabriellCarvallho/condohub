"""Reservas simultâneas — parte 3G (HU05.4, RAD §4.3).

A verificação de sobreposição e a gravação ficam na mesma transação, e o SQLite está em
modo IMMEDIATE (settings): a transação já começa com o lock de escrita, então a segunda
reserva espera a primeira e enxerga o horário ocupado. Sem o modo IMMEDIATE este teste falha.
"""

from datetime import datetime, time, timedelta
from threading import Barrier, Lock, Thread
from zoneinfo import ZoneInfo

from django.db import close_old_connections
from django.test import TransactionTestCase

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from reservas.excecoes import ConflitoDeHorario
from reservas.models import AreaComum, Reserva
from reservas.servicos import reservar

AGORA = datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo("America/Recife"))
AMANHA = AGORA.date() + timedelta(days=1)


def pedir_ao_mesmo_tempo(area, horarios):
    """Cada morador pede um horário; todos são liberados juntos por uma barreira."""
    pedidos = [(criar_usuario(Papel.MORADOR), inicio, fim) for inicio, fim in horarios]
    barreira = Barrier(len(pedidos))
    resultados: list = []
    trava = Lock()

    def pedir(morador, inicio, fim):
        close_old_connections()
        try:
            barreira.wait(timeout=10)
            resultado = reservar(
                morador,
                area.pk,
                AMANHA,
                time.fromisoformat(inicio),
                time.fromisoformat(fim),
                agora=AGORA,
            )
        except Exception as erro:  # o teste inspeciona a exceção
            resultado = erro
        finally:
            close_old_connections()
        with trava:
            resultados.append(resultado)

    threads = [Thread(target=pedir, args=pedido) for pedido in pedidos]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return resultados


class TesteConcorrenciaReservas(TransactionTestCase):
    reset_sequences = True

    def test_cinco_moradores_pedem_o_mesmo_horario_e_so_um_consegue(self):
        area = AreaComum.objects.create(nome="Salão")
        resultados = pedir_ao_mesmo_tempo(area, [("10:00", "12:00")] * 5)
        confirmadas = [r for r in resultados if isinstance(r, Reserva)]
        conflitos = [r for r in resultados if isinstance(r, ConflitoDeHorario)]
        self.assertEqual((len(confirmadas), len(conflitos)), (1, 4), resultados)
        self.assertEqual(Reserva.objects.count(), 1)

    def test_pedidos_sobrepostos_diferentes_confirmam_so_um(self):
        area = AreaComum.objects.create(nome="Quadra")
        horarios = [("10:00", "12:00"), ("11:00", "13:00"), ("11:30", "12:30")]
        resultados = pedir_ao_mesmo_tempo(area, horarios)
        self.assertEqual(sum(isinstance(r, Reserva) for r in resultados), 1, resultados)
        self.assertEqual(Reserva.objects.count(), 1)
