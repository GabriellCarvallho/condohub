"""Indicadores do condomínio no painel — parte 2G."""

from django.test import TestCase

from condominio.models import Apartamento, Morador
from condominio.painel import ProvedorCondominio
from contas.models import Papel
from core.testes.contratos import ContratoProvedor
from core.testes.fabricas import criar_usuario


class TesteProvedorCondominio(ContratoProvedor, TestCase):
    nome = "condominio"
    provedor = ProvedorCondominio()

    def test_sindico_ve_total_e_apartamentos_vazios(self):
        ocupado = Apartamento.objects.create(numero="1")
        Apartamento.objects.create(numero="2")
        Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=ocupado)
        indicadores = self.provedor.indicadores(criar_usuario(Papel.SINDICO))
        valores = {i.rotulo: i.valor for i in indicadores}
        self.assertEqual(
            valores,
            {
                "Apartamentos cadastrados": 2,
                "Moradores cadastrados": 1,
                "Apartamentos sem morador": 1,
            },
        )
        moradores = [i for i in indicadores if i.rotulo == "Moradores cadastrados"]
        self.assertEqual(moradores[0].url, "/condominio/moradores/")

    def test_morador_ve_o_proprio_apartamento(self):
        apto = Apartamento.objects.create(bloco="B", numero="7")
        morador = Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=apto)
        [indicador] = self.provedor.indicadores(morador.usuario)
        self.assertEqual(indicador.valor, "B 7")

    def test_funcionario_e_morador_sem_vinculo_nao_veem_nada(self):
        self.assertEqual(self.provedor.indicadores(criar_usuario(Papel.FUNCIONARIO)), [])
        self.assertEqual(self.provedor.indicadores(criar_usuario(Papel.MORADOR)), [])
