"""Erros de domínio do CondoHub — dono: dupla (Rodada 0)."""

from django.core.exceptions import PermissionDenied
from django.http import Http404


class ErroCondoHub(Exception):
    """Base de todos os erros de domínio."""


class PermissaoNegada(ErroCondoHub, PermissionDenied):
    """O papel do ator não permite a operação. O Django responde HTTP 403 (RAD §4.1)."""


class NaoEncontrado(ErroCondoHub, Http404):
    """Registro inexistente OU de outro morador.
    Responde 404 nos dois casos para não revelar que o registro existe (RAD §4.4)."""


class DadosInvalidos(ErroCondoHub):
    """Violação de validação ou regra de negócio. A view reexibe o formulário com as mensagens.

    erros: {nome_do_campo: mensagem}; use "__all__" para erro que não é de um campo.
    """

    def __init__(self, erros: dict[str, str]):
        super().__init__(erros)
        self.erros = erros
