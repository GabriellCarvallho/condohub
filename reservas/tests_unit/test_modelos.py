"""Testes unitários dos modelos de reservas — parte 3G."""

from datetime import date, time

from django.db import IntegrityError, transaction
from django.test import TestCase

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from reservas.models import AreaComum, Reserva


class TesteAreaComum(TestCase):
    def test_texto_e_chave_normalizada(self):
        area = AreaComum.objects.create(nome="Salão  de   Festas")
        self.assertEqual(str(area), "Salão  de   Festas")
        self.assertEqual(area.chave, "salão de festas")
        self.assertTrue(area.ativa)

    def test_banco_recusa_mesmo_nome_com_acento_e_maiuscula(self):
        # O LOWER() do SQLite não converte letras acentuadas; a chave é calculada no Python.
        AreaComum.objects.create(nome="Salão de festas")
        with self.assertRaises(IntegrityError), transaction.atomic():
            AreaComum.objects.create(nome="SALÃO DE FESTAS")

    def test_save_com_update_fields_tambem_atualiza_a_chave(self):
        area = AreaComum.objects.create(nome="Quadra")
        area.nome = "Espaço Kids"
        area.save(update_fields=["nome"])
        area.refresh_from_db()
        self.assertEqual(area.chave, "espaço kids")


class TesteReserva(TestCase):
    def setUp(self):
        self.area = AreaComum.objects.create(nome="Salão de festas")
        self.morador = criar_usuario(Papel.MORADOR)

    def test_texto(self):
        reserva = Reserva.objects.create(
            area=self.area,
            morador=self.morador,
            data=date(2027, 3, 2),
            inicio=time(10),
            fim=time(12),
        )
        self.assertEqual(str(reserva), "Salão de festas · 02/03/2027 10:00–12:00")

    def test_banco_recusa_termino_igual_ou_antes_do_inicio(self):
        for inicio, fim in ((time(10), time(10)), (time(12), time(10))):
            with (
                self.subTest(inicio=inicio, fim=fim),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                Reserva.objects.create(
                    area=self.area,
                    morador=self.morador,
                    data=date(2027, 3, 2),
                    inicio=inicio,
                    fim=fim,
                )
