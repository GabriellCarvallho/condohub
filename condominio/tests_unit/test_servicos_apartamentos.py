from django.test import TestCase

from condominio.excecoes import ApartamentoDuplicado
from condominio.models import Apartamento
from condominio.servicos import (
    atualizar_apartamento,
    cadastrar_apartamento,
    listar_apartamentos,
)
from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario


class TesteServicosApartamento(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)

    def test_cadastra_e_normaliza(self):
        apto = cadastrar_apartamento(self.sindico, " 101 ", bloco=" a ")
        self.assertEqual((apto.bloco, apto.numero), ("A", "101"))

    def test_duplicado(self):
        cadastrar_apartamento(self.sindico, "101", bloco="A")
        with self.assertRaises(ApartamentoDuplicado):
            cadastrar_apartamento(self.sindico, "101", bloco="A")

    def test_duplicado_depois_de_normalizar(self):
        cadastrar_apartamento(self.sindico, "101", bloco="A")
        with self.assertRaises(ApartamentoDuplicado):
            cadastrar_apartamento(self.sindico, "101", bloco=" a ")

    def test_duplicado_sem_bloco(self):
        cadastrar_apartamento(self.sindico, "101")
        with self.assertRaises(ApartamentoDuplicado) as ctx:
            cadastrar_apartamento(self.sindico, "101", bloco="")
        self.assertEqual(ctx.exception.erros, {"__all__": "Já existe o apartamento 101."})

    def test_numero_vazio(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            cadastrar_apartamento(self.sindico, "  ")
        self.assertIn("numero", ctx.exception.erros)

    def test_so_sindico_cadastra(self):
        for papel in (Papel.FUNCIONARIO, Papel.MORADOR):
            with self.subTest(papel=papel), self.assertRaises(PermissaoNegada):
                cadastrar_apartamento(criar_usuario(papel), "101")
        self.assertFalse(Apartamento.objects.exists())

    def test_atualiza(self):
        apto = cadastrar_apartamento(self.sindico, "101", bloco="A")
        atualizar_apartamento(self.sindico, apto.id, "102", bloco="b")
        apto.refresh_from_db()
        self.assertEqual((apto.bloco, apto.numero), ("B", "102"))

    def test_atualizar_para_combinacao_existente(self):
        cadastrar_apartamento(self.sindico, "101", bloco="A")
        outro = cadastrar_apartamento(self.sindico, "102", bloco="A")
        with self.assertRaises(ApartamentoDuplicado):
            atualizar_apartamento(self.sindico, outro.id, "101", bloco="A")
        outro.refresh_from_db()
        self.assertEqual(outro.numero, "102")

    def test_atualizar_inexistente(self):
        with self.assertRaises(NaoEncontrado):
            atualizar_apartamento(self.sindico, 9999, "101")

    def test_atualizar_so_sindico(self):
        apto = cadastrar_apartamento(self.sindico, "101")
        with self.assertRaises(PermissaoNegada):
            atualizar_apartamento(criar_usuario(Papel.MORADOR), apto.id, "102")

    def test_listar(self):
        cadastrar_apartamento(self.sindico, "202", bloco="A")
        cadastrar_apartamento(self.sindico, "101", bloco="A")
        self.assertEqual([str(a) for a in listar_apartamentos(self.sindico)], ["A 101", "A 202"])
        with self.assertRaises(PermissaoNegada):
            listar_apartamentos(criar_usuario(Papel.FUNCIONARIO))

    def test_bloco_e_numero_longos_demais(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            cadastrar_apartamento(self.sindico, "1" * 11, bloco="B" * 11)
        self.assertEqual(set(ctx.exception.erros), {"numero", "bloco"})
        self.assertFalse(Apartamento.objects.exists())

    def test_limite_de_dez_caracteres_e_aceito(self):
        apto = cadastrar_apartamento(self.sindico, "1" * 10, bloco="B" * 10)
        self.assertEqual(len(apto.numero), 10)
