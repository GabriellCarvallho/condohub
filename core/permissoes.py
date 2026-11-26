"""Controle de acesso por papel — dono: dupla (Rodada 0)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ImproperlyConfigured

from contas.models import Papel
from core.excecoes import PermissaoNegada


def exigir_papel(usuario, *papeis: Papel) -> None:
    """Primeira linha de toda função de serviço que muda ou lê dados restritos.

    Bloqueia: não (só lê atributos em memória).
    Concorrência: segura (sem estado).
    Erros: PermissaoNegada se o usuário é anônimo, está inativo ou tem papel fora de `papeis`.
    Encerramento: sem efeito colateral.
    """
    if not papeis:
        raise ValueError("Informe ao menos um papel.")
    if not getattr(usuario, "is_authenticated", False) or not usuario.is_active:
        raise PermissaoNegada("Usuário não autenticado.")
    if usuario.papel not in papeis:
        raise PermissaoNegada("Seu perfil não permite esta operação.")


class PapelRequeridoMixin(LoginRequiredMixin):
    """Para views baseadas em classe.

    Anônimo → 302 para o login; papel fora da lista → 403, mesmo acessando a URL direto (RAD §4.1).
    papeis_permitidos: obrigatório; vazio → ImproperlyConfigured na primeira requisição.
    Bloqueia: não. Concorrência: segura. Encerramento: sem efeito.
    """

    papeis_permitidos: tuple[Papel, ...] = ()

    def dispatch(self, request, *args, **kwargs):
        if not self.papeis_permitidos:
            raise ImproperlyConfigured(f"{type(self).__name__} precisa definir papeis_permitidos.")
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        exigir_papel(request.user, *self.papeis_permitidos)
        return super().dispatch(request, *args, **kwargs)
