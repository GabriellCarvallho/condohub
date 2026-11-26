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
