from threading import Barrier, Thread

from django.db import close_old_connections
from django.test import TransactionTestCase

from condominio.excecoes import ApartamentoDuplicado
from condominio.models import Apartamento
from condominio.servicos import cadastrar_apartamento
from contas.models import Papel
from core.testes.fabricas import criar_usuario


class TesteConcorrenciaApartamento(TransactionTestCase):
    def test_dois_cadastros_simultaneos_so_um_grava(self):
        sindico = criar_usuario(Papel.SINDICO)
        barreira = Barrier(2)
        resultados = []

        def cadastrar():
            try:
                barreira.wait(timeout=10)
                cadastrar_apartamento(sindico, "202", bloco="B")
                resultados.append("ok")
            except ApartamentoDuplicado:
                resultados.append("duplicado")
            finally:
                close_old_connections()

        threads = [Thread(target=cadastrar) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertEqual(sorted(resultados), ["duplicado", "ok"])
        self.assertEqual(Apartamento.objects.filter(bloco="B", numero="202").count(), 1)
