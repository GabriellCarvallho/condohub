from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.views import View

from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.permissoes import PapelRequeridoMixin, exigir_papel
from core.testes.fabricas import criar_usuario


class ViewSoSindico(PapelRequeridoMixin, View):
    papeis_permitidos = (Papel.SINDICO,)

    def get(self, request):
        return HttpResponse("ok")


class ViewSemPapeis(PapelRequeridoMixin, View):
    def get(self, request):
        return HttpResponse("ok")


class TesteExigirPapel(TestCase):
    def test_papel_permitido_passa(self):
        exigir_papel(criar_usuario(Papel.SINDICO), Papel.SINDICO)

    def test_papel_errado_levanta(self):
        with self.assertRaises(PermissaoNegada):
            exigir_papel(criar_usuario(Papel.MORADOR), Papel.SINDICO)

    def test_anonimo_levanta(self):
        with self.assertRaises(PermissaoNegada):
            exigir_papel(AnonymousUser(), Papel.SINDICO)

    def test_inativo_levanta(self):
        with self.assertRaises(PermissaoNegada):
            exigir_papel(criar_usuario(Papel.SINDICO, is_active=False), Papel.SINDICO)

    def test_sem_papeis_e_erro_de_programacao(self):
        with self.assertRaises(ValueError):
            exigir_papel(criar_usuario(Papel.SINDICO))


class TestePapelRequeridoMixin(TestCase):
    def setUp(self):
        self.rf = RequestFactory()

    def _get(self, view, usuario):
        request = self.rf.get("/x/")
        request.user = usuario
        return view.as_view()(request)

    def test_anonimo_redireciona(self):
        resposta = self._get(ViewSoSindico, AnonymousUser())
        self.assertEqual(resposta.status_code, 302)
        self.assertIn("/contas/login/", resposta["Location"])

    def test_sindico_recebe_200(self):
        self.assertEqual(self._get(ViewSoSindico, criar_usuario(Papel.SINDICO)).status_code, 200)

    def test_morador_recebe_permissao_negada(self):
        with self.assertRaises(PermissaoNegada):
            self._get(ViewSoSindico, criar_usuario(Papel.MORADOR))

    def test_sem_papeis_configurados(self):
        with self.assertRaises(ImproperlyConfigured):
            self._get(ViewSemPapeis, criar_usuario(Papel.SINDICO))


class TesteExcecoes(TestCase):
    def test_hierarquia_http(self):
        from django.core.exceptions import PermissionDenied
        from django.http import Http404

        self.assertTrue(issubclass(PermissaoNegada, PermissionDenied))
        self.assertTrue(issubclass(NaoEncontrado, Http404))

    def test_dados_invalidos_guarda_erros(self):
        erro = DadosInvalidos({"titulo": "Obrigatório."})
        self.assertEqual(erro.erros, {"titulo": "Obrigatório."})
