"""Regras de áreas comuns e reservas — parte 3G (Gabriel).

Todas: Bloqueia: sim (acessam o banco). As que gravam são atômicas: se a requisição
cair no meio, nada fica pela metade.
"""

from datetime import date, datetime, time

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone

from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.permissoes import exigir_papel
from reservas.excecoes import AreaIndisponivel, ConflitoDeHorario, IntervaloInvalido
from reservas.models import AreaComum, Reserva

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


# ---------------------------------------------------------------- reservas


def horarios_ocupados(ator: Usuario, area_id: int, data: date) -> list[tuple[time, time]]:
    """Intervalos já reservados na área e na data, ordenados, SEM dizer quem reservou (§4.4).

    Só leitura: a resposta pode ficar desatualizada no instante seguinte; a garantia real
    contra conflito está em `reservar`.
    Erros: PermissaoNegada (anônimo), NaoEncontrado (área).
    """
    area = obter_area(ator, area_id)
    return list(
        Reserva.objects.filter(area=area, data=data).order_by("inicio").values_list("inicio", "fim")
    )


def reservar(
    ator: Usuario,
    area_id: int,
    data: date,
    inicio: time,
    fim: time,
    agora: datetime | None = None,
) -> Reserva:
    """Reserva a área e confirma automaticamente se não houver conflito (HU05.2, HU05.3).

    Ordem das checagens: papel → área existe e está ativa → intervalo válido
    (fim > início, HU05.5) → não está no passado → sobreposição (HU05.4).
    Sobreposição = mesma área, mesma data e (inicio < outro.fim e fim > outro.inicio).

    Bloqueia: sim, e pode ESPERAR até 5 s pelo lock de escrita do SQLite (modo IMMEDIATE).
              Se esgotar, propaga OperationalError ("database is locked").
    Concorrência: segura. A verificação e a gravação acontecem na mesma transação, que já
                  começa com o lock de escrita; duas reservas sobrepostas simultâneas →
                  uma grava, a outra recebe ConflitoDeHorario.
    Erros: PermissaoNegada (não morador), NaoEncontrado (área), AreaIndisponivel,
           IntervaloInvalido, ConflitoDeHorario.
    Encerramento: atômica; nunca fica reserva pela metade.
    `agora` existe só para testes (relógio falso); None = horário atual.
    """
    exigir_papel(ator, Papel.MORADOR)
    area = AreaComum.objects.filter(pk=area_id).first()
    if area is None:
        raise NaoEncontrado("Área não encontrada.")
    if not area.ativa:
        raise AreaIndisponivel({"area": "Esta área está desativada para reservas."})
    if fim <= inicio:
        raise IntervaloInvalido({"fim": "O término deve ser depois do início."})
    agora = timezone.localtime(agora) if agora else timezone.localtime()
    if data < agora.date() or (data == agora.date() and inicio <= agora.time()):
        raise IntervaloInvalido({"data": "Não é possível reservar um horário que já passou."})

    with transaction.atomic():
        conflito = Reserva.objects.filter(
            area=area, data=data, inicio__lt=fim, fim__gt=inicio
        ).exists()
        if conflito:
            raise ConflitoDeHorario({"__all__": "Horário indisponível nesta área."})
        return Reserva.objects.create(area=area, morador=ator, data=data, inicio=inicio, fim=fim)


def listar_reservas(
    ator: Usuario, *, area_id: int | None = None, data: date | None = None
) -> QuerySet[Reserva]:
    """MORADOR: só as próprias (HU05.6, §4.4). SINDICO: todas (§2.1).
    FUNCIONARIO: PermissaoNegada (o RAD não prevê). Ordem: data, início. Só leitura.
    """
    exigir_papel(ator, Papel.MORADOR, Papel.SINDICO)
    reservas = Reserva.objects.select_related("area", "morador")
    if ator.papel == Papel.MORADOR:
        reservas = reservas.filter(morador=ator)
    if area_id is not None:
        reservas = reservas.filter(area_id=area_id)
    if data is not None:
        reservas = reservas.filter(data=data)
    return reservas


def proximas_reservas(ator: Usuario) -> QuerySet[Reserva]:
    """As reservas do morador de hoje em diante. Só morador."""
    if ator.papel != Papel.MORADOR:
        raise PermissaoNegada("Apenas moradores têm reservas próprias.")
    return listar_reservas(ator).filter(data__gte=timezone.localdate())
