"""Registro de indicadores e menu do painel.

CONTRATO definido na Rodada 0 (dupla). IMPLEMENTAÇÃO: parte 1G (Gabriel).
Até a 1G, as funções levantam NotImplementedError — ninguém chama antes da Rodada 2.
"""

from dataclasses import dataclass
from typing import Protocol

from contas.models import Papel


@dataclass(frozen=True)
class Indicador:
    rotulo: str  # ex.: "Ocorrências abertas"
    valor: int | str
    url: str | None = None  # link para a lista correspondente


@dataclass(frozen=True)
class ItemMenu:
    rotulo: str
    url_name: str  # ex.: "ocorrencias:lista"
    papeis: frozenset[Papel]  # quem vê o item


class ProvedorIndicadores(Protocol):
    def indicadores(self, usuario) -> list[Indicador]:
        """Indicadores que esse usuário pode ver; lista vazia se o papel não vê nada.

        Bloqueia: sim (consulta o banco).
        Concorrência: só leitura, segura.
        Erros: não deve levantar; exceção aqui é bug (o painel não a captura).
        Encerramento: sem efeito.
        """
        ...


def registrar_provedor(nome: str, provedor: ProvedorIndicadores) -> None:
    """Chamar apenas em AppConfig.ready() de cada app.

    Bloqueia: não. Concorrência: NÃO é thread-safe; é seguro porque só roda na inicialização.
    Erros: ValueError se `nome` já estiver registrado.
    Encerramento: o registro dura enquanto o processo durar.
    """
    raise NotImplementedError("Parte 1G")


def registrar_menu(item: ItemMenu) -> None:
    """Mesmas regras de registrar_provedor. ValueError se url_name já estiver registrado."""
    raise NotImplementedError("Parte 1G")


def provedores() -> list[tuple[str, ProvedorIndicadores]]:
    """Em ordem de registro. Bloqueia: não. Concorrência: leitura segura após a inicialização."""
    raise NotImplementedError("Parte 1G")


def menu_para(usuario) -> list[ItemMenu]:
    """Itens visíveis ao papel do usuário. Anônimo → []. Bloqueia: não."""
    raise NotImplementedError("Parte 1G")
