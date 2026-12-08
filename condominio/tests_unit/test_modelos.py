from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from condominio.models import Apartamento, Morador
from contas.models import Papel
from core.testes.fabricas import criar_usuario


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


class TesteModeloMorador(TestCase):
    def _morador(self, apartamento, **campos):
        return Morador.objects.create(
            usuario=criar_usuario(Papel.MORADOR, **campos), apartamento=apartamento
        )

    def test_str_mostra_pessoa_e_apartamento(self):
        apto = Apartamento.objects.create(bloco="A", numero="1")
        morador = self._morador(apto, first_name="Ana", last_name="Lima")
        self.assertEqual(str(morador), "Ana Lima (A 1)")

    def test_apartamento_com_morador_nao_pode_ser_apagado(self):
        apto = Apartamento.objects.create(numero="1")
        self._morador(apto)
        with self.assertRaises(ProtectedError):
            apto.delete()

    def test_conta_so_tem_um_vinculo(self):
        morador = self._morador(Apartamento.objects.create(numero="1"))
        outro = Apartamento.objects.create(numero="2")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Morador.objects.create(usuario=morador.usuario, apartamento=outro)

    def test_apartamento_aceita_varios_moradores(self):
        apto = Apartamento.objects.create(numero="1")
        self._morador(apto)
        self._morador(apto)
        self.assertEqual(apto.moradores.count(), 2)
