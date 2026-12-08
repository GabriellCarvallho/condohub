"""Contrato congelado de apartamento_do_morador(), usado pela parte 3F (visitantes)."""

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from condominio.models import Apartamento, Morador
from condominio.servicos import apartamento_do_morador
from contas.models import Papel
from core.excecoes import NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario


class TesteContratoApartamentoDoMorador(TestCase):
    def test_morador_recebe_o_seu_apartamento(self):
        apto = Apartamento.objects.create(bloco="C", numero="5")
        morador = Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=apto)
        self.assertEqual(apartamento_do_morador(morador.usuario), apto)

    def test_nunca_devolve_o_apartamento_de_outro_morador(self):
        meu = Apartamento.objects.create(numero="1")
        outro = Apartamento.objects.create(numero="2")
        eu = Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=meu)
        Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=outro)
        self.assertEqual(apartamento_do_morador(eu.usuario), meu)

    def test_sindico_e_funcionario_recebem_permissao_negada(self):
        for papel in (Papel.SINDICO, Papel.FUNCIONARIO):
            with self.subTest(papel=papel), self.assertRaises(PermissaoNegada):
                apartamento_do_morador(criar_usuario(papel))

    def test_anonimo_recebe_permissao_negada(self):
        with self.assertRaises(PermissaoNegada):
            apartamento_do_morador(AnonymousUser())

    def test_morador_sem_vinculo_recebe_nao_encontrado(self):
        with self.assertRaises(NaoEncontrado):
            apartamento_do_morador(criar_usuario(Papel.MORADOR))
