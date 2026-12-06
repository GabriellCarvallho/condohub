from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase

from contas.models import Papel, Usuario
from contas.servicos import criar_usuario as criar_conta
from core.excecoes import DadosInvalidos
from core.testes.fabricas import SENHA_TESTE, criar_usuario


class TesteUsuario(TestCase):
    def test_usuario_tem_papel(self):
        usuario = criar_usuario(Papel.FUNCIONARIO)
        self.assertEqual(usuario.papel, Papel.FUNCIONARIO)
        self.assertTrue(usuario.check_password(SENHA_TESTE))

    def test_usernames_unicos_na_fabrica(self):
        self.assertNotEqual(criar_usuario().username, criar_usuario().username)


class TesteFluxoLogin(TestCase):
    def test_login_redireciona_para_painel(self):
        usuario = criar_usuario(Papel.SINDICO)
        resposta = self.client.post(
            "/contas/login/", {"username": usuario.username, "password": SENHA_TESTE}
        )
        self.assertRedirects(resposta, "/")

    def test_painel_exige_login(self):
        self.assertRedirects(self.client.get("/"), "/contas/login/?next=/")


class TesteLoginLogout(TestCase):
    def test_senha_errada_nao_cria_sessao(self):
        usuario = criar_usuario()
        resposta = self.client.post(
            "/contas/login/", {"username": usuario.username, "password": "errada"}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Usuário ou senha incorretos.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_usuario_inativo_nao_entra(self):
        usuario = criar_usuario(is_active=False)
        self.client.post("/contas/login/", {"username": usuario.username, "password": SENHA_TESTE})
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_por_get_retorna_405(self):
        self.client.force_login(criar_usuario())
        self.assertEqual(self.client.get("/contas/logout/").status_code, 405)

    def test_logout_por_post_encerra_sessao(self):
        self.client.force_login(criar_usuario())
        resposta = self.client.post("/contas/logout/")
        self.assertRedirects(resposta, "/contas/login/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_painel_mostra_botao_sair(self):
        self.client.force_login(criar_usuario())
        self.assertContains(self.client.get("/"), "Sair")


class TesteServicoCriarUsuario(TestCase):
    def test_cria_usuario_ativo_com_papel(self):
        usuario = criar_conta("joana", "Senha-Forte-2026", Papel.SINDICO, nome="Joana")
        self.assertTrue(usuario.is_active)
        self.assertEqual(usuario.papel, Papel.SINDICO)
        self.assertTrue(usuario.check_password("Senha-Forte-2026"))

    def test_username_repetido(self):
        criar_conta("joana", "Senha-Forte-2026", Papel.SINDICO)
        with self.assertRaises(DadosInvalidos) as ctx:
            criar_conta("joana", "Outra-Senha-2026", Papel.FUNCIONARIO)
        self.assertIn("username", ctx.exception.erros)
        self.assertEqual(Usuario.objects.count(), 1)

    def test_senha_fraca(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            criar_conta("joana", "123", Papel.SINDICO)
        self.assertIn("senha", ctx.exception.erros)
        self.assertFalse(Usuario.objects.exists())

    def test_papel_invalido(self):
        with self.assertRaises(DadosInvalidos) as ctx:
            criar_conta("joana", "Senha-Forte-2026", "ADMIN")
        self.assertIn("papel", ctx.exception.erros)


class TesteComandoCriarUsuario(TestCase):
    def test_comando_cria_usuario(self):
        saida = StringIO()
        call_command(
            "criar_usuario",
            "pedro",
            "--papel",
            "FUNCIONARIO",
            "--senha",
            "Senha-Forte-2026",
            stdout=saida,
        )
        self.assertEqual(Usuario.objects.get(username="pedro").papel, Papel.FUNCIONARIO)
        self.assertIn("criado", saida.getvalue())

    def test_comando_sem_papel_da_erro(self):
        with self.assertRaises(CommandError):
            call_command("criar_usuario", "pedro", "--senha", "Senha-Forte-2026")

    def test_comando_com_senha_fraca_da_erro(self):
        with self.assertRaises(CommandError):
            call_command("criar_usuario", "pedro", "--papel", "SINDICO", "--senha", "123")
