"""Regras de áreas comuns e reservas — parte 3G (Gabriel).

Todas: Bloqueia: sim (acessam o banco). As que gravam são atômicas: se a requisição
cair no meio, nada fica pela metade.
"""

from django.db import IntegrityError, transaction
from django.db.models import QuerySet

from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos, NaoEncontrado
from core.permissoes import exigir_papel
from reservas.models import AreaComum

TODOS = (Papel.SINDICO, Papel.FUNCIONARIO, Papel.MORADOR)


# ---------------------------------------------------------------- áreas comuns


def _validar_nome(nome: str, ignorar_id: int | None = None) -> str:
    nome = (nome or "").strip()
    if not nome:
        raise DadosInvalidos({"nome": "Obrigatório."})
    if len(nome) > 80:
        raise DadosInvalidos({"nome": "Use no máximo 80 caracteres."})
    nome = " ".join(nome.split())
    repetidas = AreaComum.objects.filter(chave=AreaComum.chave_de(nome))
    if ignorar_id is not None:
        repetidas = repetidas.exclude(pk=ignorar_id)
    if repetidas.exists():
        raise DadosInvalidos({"nome": "Já existe uma área com esse nome."})
    return nome


def cadastrar_area(ator: Usuario, nome: str, descricao: str = "") -> AreaComum:
    """Só síndico (RAD §2.1: gerenciar as áreas comuns). A área nasce ativa.

    O nome é comparado sem diferenciar maiúsculas, inclusive acentuadas ("SALÃO" = "salão"),
    e espaços repetidos são reduzidos a um.
    Concorrência: segura; a unicidade da chave normalizada é garantida pelo banco.
    Erros: PermissaoNegada, DadosInvalidos({"nome": "Obrigatório." | "Já existe…"}).
    """
    exigir_papel(ator, Papel.SINDICO)
    nome = _validar_nome(nome)
    try:
        with transaction.atomic():
            return AreaComum.objects.create(nome=nome, descricao=(descricao or "").strip())
    except IntegrityError as erro:
        raise DadosInvalidos({"nome": "Já existe uma área com esse nome."}) from erro


def atualizar_area(
    ator: Usuario,
    area_id: int,
    *,
    nome: str | None = None,
    descricao: str | None = None,
    ativa: bool | None = None,
) -> AreaComum:
    """Só síndico. None = não altera. Desativar NÃO cancela reservas já feitas.

    Concorrência: última escrita vence. Erros: PermissaoNegada, NaoEncontrado, DadosInvalidos.
    """
    exigir_papel(ator, Papel.SINDICO)
    area = obter_area(ator, area_id)
    if nome is not None:
        area.nome = _validar_nome(nome, ignorar_id=area.pk)
    if descricao is not None:
        area.descricao = descricao.strip()
    if ativa is not None:
        area.ativa = ativa
    try:
        with transaction.atomic():
            area.save()
    except IntegrityError as erro:
        raise DadosInvalidos({"nome": "Já existe uma área com esse nome."}) from erro
    return area


def obter_area(ator: Usuario, area_id: int) -> AreaComum:
    """Qualquer autenticado. Morador e funcionário só enxergam áreas ativas.

    Erros: PermissaoNegada (anônimo), NaoEncontrado (inexistente, ou inativa para não síndico).
    """
    exigir_papel(ator, *TODOS)
    try:
        return listar_areas(ator, apenas_ativas=False).get(pk=area_id)
    except (AreaComum.DoesNotExist, ValueError, TypeError) as erro:
        raise NaoEncontrado("Área não encontrada.") from erro


def listar_areas(ator: Usuario, apenas_ativas: bool = True) -> QuerySet[AreaComum]:
    """Qualquer autenticado (HU05.1). Só o síndico pode ver as inativas. Só leitura."""
    exigir_papel(ator, *TODOS)
    areas = AreaComum.objects.all()
    if apenas_ativas or ator.papel != Papel.SINDICO:
        areas = areas.filter(ativa=True)
    return areas
