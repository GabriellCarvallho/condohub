from django.db import IntegrityError
from django.test import TestCase

from condominio.models import Apartamento


class TesteModeloApartamento(TestCase):
    def test_str_com_e_sem_bloco(self):
        self.assertEqual(str(Apartamento(bloco="A", numero="101")), "A 101")
        self.assertEqual(str(Apartamento(numero="101")), "101")

    def test_bloco_padrao_e_vazio_e_nao_nulo(self):
        apto = Apartamento.objects.create(numero="101")
        self.assertEqual(apto.bloco, "")

    def test_banco_barra_bloco_e_numero_repetidos(self):
        Apartamento.objects.create(bloco="A", numero="101")
        with self.assertRaises(IntegrityError):
            Apartamento.objects.create(bloco="A", numero="101")

    def test_banco_barra_repetido_sem_bloco(self):
        Apartamento.objects.create(numero="101")
        with self.assertRaises(IntegrityError):
            Apartamento.objects.create(numero="101")

    def test_mesmo_numero_em_blocos_diferentes_pode(self):
        Apartamento.objects.create(bloco="A", numero="101")
        Apartamento.objects.create(bloco="B", numero="101")
        self.assertEqual(Apartamento.objects.count(), 2)

    def test_ordenado_por_bloco_e_numero(self):
        for bloco, numero in [("B", "101"), ("A", "202"), ("A", "101")]:
            Apartamento.objects.create(bloco=bloco, numero=numero)
        self.assertEqual([str(a) for a in Apartamento.objects.all()], ["A 101", "A 202", "B 101"])
