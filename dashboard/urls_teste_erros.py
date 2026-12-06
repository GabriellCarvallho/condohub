"""URLs só para testes: rotas que levantam os erros de domínio."""

from django.urls import path

from condohub.urls import urlpatterns as urls_do_projeto
from core.excecoes import NaoEncontrado, PermissaoNegada


def levanta_permissao_negada(request):
    raise PermissaoNegada("Seu perfil não permite esta operação.")


def levanta_nao_encontrado(request):
    raise NaoEncontrado("Registro inexistente.")


urlpatterns = [
    path("teste/403/", levanta_permissao_negada),
    path("teste/404/", levanta_nao_encontrado),
    *urls_do_projeto,
]
