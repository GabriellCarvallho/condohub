"""Fábricas de dados falsos para testes — dono: dupla."""

from itertools import count

from contas.models import Papel, Usuario

SENHA_TESTE = "senha-teste-123"
_seq = count(1)


def criar_usuario(papel: Papel = Papel.MORADOR, **campos) -> Usuario:
    """Usuário falso, ativo, com username único e senha SENHA_TESTE."""
    n = next(_seq)
    campos.setdefault("username", f"{papel.lower()}{n}")
    campos.setdefault("first_name", f"{papel.label} {n}")
    return Usuario.objects.create_user(password=SENHA_TESTE, papel=papel, **campos)
