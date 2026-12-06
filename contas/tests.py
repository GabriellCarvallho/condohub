from django.test import TestCase

from contas.models import Papel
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
