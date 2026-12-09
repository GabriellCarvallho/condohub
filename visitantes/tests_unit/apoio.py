"""Apoio aos testes de visitantes usando o modelo real do condomínio."""

from condominio.models import Apartamento, Morador


def criar_apartamento(bloco: str, numero: str, morador=None) -> Apartamento:
    apartamento = Apartamento.objects.create(bloco=bloco, numero=numero)
    if morador is not None:
        Morador.objects.create(usuario=morador, apartamento=apartamento)
    return apartamento
