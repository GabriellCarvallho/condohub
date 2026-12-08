"""Testes unitários dos serviços de moradores — parte 2G (HU01)."""

from unittest import mock

from django.test import TestCase

from condominio import servicos
from condominio.excecoes import ApartamentoInexistente
from condominio.models import Apartamento, Morador
from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario

SENHA = "Condominio#2026"


class TesteCadastrarMorador(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.apto = Apartamento.objects.create(bloco="A", numero="101")

    def _cadastrar(self, **mudancas):
        dados = {
            "nome": "Ana Lima",
            "email": "ana@exemplo.com",
            "telefone": "83999990000",
            "apartamento_id": self.apto.pk,
            "username": "ana",
            "senha_inicial": SENHA,
        }
        dados.update(mudancas)
        return servicos.cadastrar_morador(self.sindico, **dados)

    def test_caminho_que_funciona_cria_conta_e_vinculo(self):
        morador = self._cadastrar()
        self.assertEqual(morador.apartamento, self.apto)
        self.assertEqual(morador.usuario.papel, Papel.MORADOR)
        self.assertEqual(morador.usuario.first_name, "Ana Lima")
        self.assertTrue(morador.usuario.check_password(SENHA))

    def test_recusa_apartamento_inexistente_e_nao_grava_nada(self):
        with self.assertRaises(ApartamentoInexistente) as ctx:
            self._cadastrar(apartamento_id=9999)
        self.assertEqual(ctx.exception.erros["apartamento"], "Apartamento não cadastrado.")
        self.assertFalse(Usuario.objects.filter(username="ana").exists())
        self.assertFalse(Morador.objects.exists())

    def test_apartamento_inexistente_tambem_informa_nome_vazio(self):
        with self.assertRaises(ApartamentoInexistente) as ctx:
            self._cadastrar(nome=" ", apartamento_id=9999)
        self.assertEqual(set(ctx.exception.erros), {"nome", "apartamento"})

    def test_recusa_quem_nao_e_sindico_e_nao_grava_nada(self):
        for papel in (Papel.FUNCIONARIO, Papel.MORADOR):
            with self.subTest(papel=papel), self.assertRaises(PermissaoNegada):
                servicos.cadastrar_morador(
                    criar_usuario(papel),
                    nome="X",
                    email="",
                    telefone="",
                    apartamento_id=self.apto.pk,
                    username=f"x{papel}",
                    senha_inicial=SENHA,
                )
        self.assertFalse(Morador.objects.exists())

    def test_nome_vazio_ou_longo(self):
        for nome in ("  ", "x" * 151):
            with self.subTest(nome=len(nome)), self.assertRaises(DadosInvalidos) as ctx:
                self._cadastrar(nome=nome)
            self.assertIn("nome", ctx.exception.erros)

    def test_username_repetido(self):
        self._cadastrar()
        with self.assertRaises(DadosInvalidos) as ctx:
            self._cadastrar()
        self.assertEqual(ctx.exception.erros["username"], "Já existe.")

    def test_senha_fraca_nao_grava(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            self._cadastrar(username="bia", senha_inicial="123")
        self.assertIn("senha", ctx.exception.erros)
        self.assertFalse(Usuario.objects.filter(username="bia").exists())

    def test_falha_no_vinculo_desfaz_a_conta(self):
        with (
            mock.patch.object(Morador.objects, "create", side_effect=RuntimeError("falha")),
            self.assertRaises(RuntimeError),
        ):
            self._cadastrar()
        self.assertFalse(Usuario.objects.filter(username="ana").exists())


class TesteAtualizarEListarMoradores(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.apto = Apartamento.objects.create(bloco="A", numero="101")
        self.morador = servicos.cadastrar_morador(
            self.sindico,
            nome="Ana",
            email="ana@exemplo.com",
            telefone="",
            apartamento_id=self.apto.pk,
            username="ana",
            senha_inicial=SENHA,
        )

    def test_atualiza_contato_e_apartamento(self):
        outro = Apartamento.objects.create(bloco="B", numero="2")
        servicos.atualizar_morador(
            self.sindico,
            self.morador.pk,
            nome="Ana Souza",
            telefone=" 83 ",
            apartamento_id=outro.pk,
        )
        self.morador.refresh_from_db()
        self.morador.usuario.refresh_from_db()
        self.assertEqual(self.morador.apartamento, outro)
        self.assertEqual(self.morador.usuario.first_name, "Ana Souza")
        self.assertEqual(self.morador.usuario.telefone, "83")
        self.assertEqual(self.morador.usuario.email, "ana@exemplo.com")  # None = não altera

    def test_atualiza_email(self):
        servicos.atualizar_morador(self.sindico, self.morador.pk, email=" novo@exemplo.com ")
        self.morador.usuario.refresh_from_db()
        self.assertEqual(self.morador.usuario.email, "novo@exemplo.com")

    def test_atualizar_com_erros(self):
        with self.assertRaises(ApartamentoInexistente):
            servicos.atualizar_morador(self.sindico, self.morador.pk, apartamento_id=9999)
        with self.assertRaises(DadosInvalidos):
            servicos.atualizar_morador(self.sindico, self.morador.pk, nome="")
        with self.assertRaises(NaoEncontrado):
            servicos.atualizar_morador(self.sindico, 9999, nome="x")
        with self.assertRaises(PermissaoNegada):
            servicos.atualizar_morador(criar_usuario(Papel.MORADOR), self.morador.pk, nome="x")
        self.morador.usuario.refresh_from_db()
        self.assertEqual(self.morador.usuario.first_name, "Ana")

    def test_obter(self):
        self.assertEqual(servicos.obter_morador(self.sindico, self.morador.pk), self.morador)
        with self.assertRaises(NaoEncontrado):
            servicos.obter_morador(self.sindico, "abc")

    def test_listar_e_filtrar(self):
        outro = Apartamento.objects.create(numero="9")
        Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=outro)
        self.assertEqual(servicos.listar_moradores(self.sindico).count(), 2)
        self.assertEqual(servicos.listar_moradores(self.sindico, outro.pk).count(), 1)
        with self.assertRaises(PermissaoNegada):
            servicos.listar_moradores(criar_usuario(Papel.FUNCIONARIO))

    def test_apartamentos_trazem_total_de_moradores(self):
        apto = servicos.listar_apartamentos(self.sindico).get(pk=self.apto.pk)
        self.assertEqual(apto.total_moradores, 1)

    def test_obter_apartamento(self):
        self.assertEqual(servicos.obter_apartamento(self.sindico, self.apto.pk), self.apto)
        for invalido in (9999, "abc"):
            with self.subTest(invalido=invalido), self.assertRaises(NaoEncontrado):
                servicos.obter_apartamento(self.sindico, invalido)


class TesteMeuCadastro(TestCase):
    def test_morador_ve_o_proprio_vinculo(self):
        apto = Apartamento.objects.create(numero="5")
        morador = Morador.objects.create(usuario=criar_usuario(Papel.MORADOR), apartamento=apto)
        self.assertEqual(servicos.meu_cadastro(morador.usuario), morador)

    def test_sem_vinculo(self):
        with self.assertRaises(NaoEncontrado):
            servicos.meu_cadastro(criar_usuario(Papel.MORADOR))

    def test_outro_papel(self):
        with self.assertRaises(PermissaoNegada):
            servicos.meu_cadastro(criar_usuario(Papel.SINDICO))
