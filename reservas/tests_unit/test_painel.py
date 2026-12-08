"""Indicadores de reservas no painel — parte 3G."""

from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone

from contas.models import Papel
from core.testes.contratos import ContratoProvedor
from core.testes.fabricas import criar_usuario
from reservas.models import AreaComum, Reserva
from reservas.painel import ProvedorReservas


class TesteProvedorReservas(ContratoProvedor, TestCase):
    nome = "reservas"
    provedor = ProvedorReservas()

    def test_valores_por_papel(self):
        area = AreaComum.objects.create(nome="Churrasqueira")
        morador = criar_usuario(Papel.MORADOR)
        hoje = timezone.localdate()
        for dias in (0, 3, -3):
            Reserva.objects.create(
                area=area,
                morador=morador,
                data=hoje + timedelta(days=dias),
                inicio=time(10),
                fim=time(11),
            )
        [do_morador] = self.provedor.indicadores(morador)
        self.assertEqual(do_morador.valor, 2)  # hoje e daqui a 3 dias
        [do_sindico] = self.provedor.indicadores(criar_usuario(Papel.SINDICO))
        self.assertEqual(do_sindico.valor, 1)  # só as de hoje
        self.assertIn(f"data={hoje.isoformat()}", do_sindico.url)
        self.assertEqual(self.provedor.indicadores(criar_usuario(Papel.FUNCIONARIO)), [])
