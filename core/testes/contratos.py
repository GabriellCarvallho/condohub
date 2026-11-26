"""Suítes de contrato reutilizáveis — dono: dupla.

Uso:
    class TesteAcessoListaOcorrencias(ContratoAcesso, TestCase):
        url_name = "ocorrencias:lista"
        papeis_permitidos = {Papel.MORADOR, Papel.SINDICO, Papel.FUNCIONARIO}
"""

from django.conf import settings
from django.shortcuts import resolve_url
from django.urls import reverse

from contas.models import Papel
from core.testes.fabricas import criar_usuario


class ContratoAcesso:
    """Mixin de TestCase: anônimo → 302 login; permitidos → 200; negados → 403."""

    url_name: str = ""
    url_kwargs: dict = {}
    papeis_permitidos: set[Papel] = set()
    metodo: str = "get"
    dados: dict = {}
    status_permitido: int = 200

    def _url(self) -> str:
        return reverse(self.url_name, kwargs=self.url_kwargs)

    def _requisitar(self):
        return getattr(self.client, self.metodo)(self._url(), self.dados)

    def test_anonimo_redireciona_para_login(self):
        resposta = self._requisitar()
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta["Location"].startswith(resolve_url(settings.LOGIN_URL)))

    def test_papeis_permitidos(self):
        for papel in self.papeis_permitidos:
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                self.assertEqual(self._requisitar().status_code, self.status_permitido)

    def test_papeis_negados_recebem_403(self):
        for papel in set(Papel) - set(self.papeis_permitidos):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                self.assertEqual(self._requisitar().status_code, 403)


class ContratoProvedor:
    """Mixin de TestCase para qualquer ProvedorIndicadores. Defina `nome` e `provedor`."""

    nome: str = ""
    provedor = None

    def test_devolve_lista_de_indicador_para_cada_papel(self):
        from core.painel import Indicador

        for papel in Papel:
            with self.subTest(papel=papel):
                resultado = self.provedor.indicadores(criar_usuario(papel))
                self.assertIsInstance(resultado, list)
                self.assertTrue(all(isinstance(i, Indicador) for i in resultado))

    def test_registrado_no_painel(self):
        from core.painel import provedores

        self.assertIn(self.nome, [nome for nome, _ in provedores()])
