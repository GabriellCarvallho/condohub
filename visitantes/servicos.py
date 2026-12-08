from datetime import date, datetime

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone

from contas.models import Papel, Usuario
from core.excecoes import NaoEncontrado
from core.permissoes import exigir_papel

try:
    from condominio.servicos import apartamento_do_morador
except ImportError:

    def apartamento_do_morador(ator: Usuario):
        from .models import Apartamento

        try:
            return Apartamento.objects.get(morador=ator)
        except Apartamento.DoesNotExist as exc:
            raise NaoEncontrado({"apartamento": "Morador sem apartamento cadastrado."}) from exc


from .excecoes import (
    AutorizacaoInvalida,
    EntradaJaAberta,
    EntradaNaoPermitida,
    SaidaSemEntrada,
)
from .models import AutorizacaoVisita, RegistroAcesso


def _momento(agora: datetime | None) -> datetime:
    return agora if agora is not None else timezone.now()


def verificar_acesso_autorizacao(ator: Usuario) -> None:
    exigir_papel(ator, Papel.MORADOR)


def verificar_acesso_entrada_saida(ator: Usuario) -> None:
    exigir_papel(ator, Papel.FUNCIONARIO)


def autorizar_visitante(
    ator: Usuario,
    nome_visitante: str,
    data_prevista: date,
    agora: datetime | None = None,
) -> AutorizacaoVisita:
    exigir_papel(ator, Papel.MORADOR)
    nome = nome_visitante.strip()
    erros = {}
    if not nome:
        erros["nome_visitante"] = "Obrigatório."
    hoje = timezone.localtime(_momento(agora)).date()
    if data_prevista < hoje:
        erros["data_prevista"] = "Data passada."
    if erros:
        raise AutorizacaoInvalida(erros)
    apartamento = apartamento_do_morador(ator)
    return AutorizacaoVisita.objects.create(
        nome_visitante=nome,
        data_prevista=data_prevista,
        apartamento=apartamento,
        autorizado_por=ator,
    )


def listar_autorizacoes(ator: Usuario, data: date | None = None) -> QuerySet[AutorizacaoVisita]:
    exigir_papel(ator, Papel.MORADOR, Papel.FUNCIONARIO, Papel.SINDICO)
    queryset = AutorizacaoVisita.objects.select_related("apartamento", "autorizado_por")
    if ator.papel == Papel.MORADOR:
        queryset = queryset.filter(autorizado_por=ator)
    if data is not None:
        queryset = queryset.filter(data_prevista=data)
    return queryset.order_by("data_prevista", "nome_visitante", "id")


def registrar_entrada(
    ator: Usuario, autorizacao_id: int, agora: datetime | None = None
) -> RegistroAcesso:
    exigir_papel(ator, Papel.FUNCIONARIO)
    momento = _momento(agora)
    try:
        autorizacao = AutorizacaoVisita.objects.get(pk=autorizacao_id)
    except AutorizacaoVisita.DoesNotExist as exc:
        raise NaoEncontrado({"autorizacao": "Autorização não encontrada."}) from exc
    if autorizacao.data_prevista != timezone.localtime(momento).date():
        raise EntradaNaoPermitida({"__all__": "Autorização não é válida para hoje."})
    try:
        with transaction.atomic():
            return RegistroAcesso.objects.create(
                autorizacao=autorizacao,
                entrada_em=momento,
                entrada_por=ator,
            )
    except IntegrityError as exc:
        raise EntradaJaAberta({"__all__": "Visitante já está no condomínio."}) from exc


def registrar_saida(
    ator: Usuario, registro_id: int, agora: datetime | None = None
) -> RegistroAcesso:
    exigir_papel(ator, Papel.FUNCIONARIO)
    momento = _momento(agora)
    try:
        RegistroAcesso.objects.get(pk=registro_id)
    except RegistroAcesso.DoesNotExist as exc:
        raise NaoEncontrado({"registro": "Registro de acesso não encontrado."}) from exc
    alterados = RegistroAcesso.objects.filter(pk=registro_id, saida_em__isnull=True).update(
        saida_em=momento, saida_por=ator
    )
    if not alterados:
        raise SaidaSemEntrada({"__all__": "Não há entrada em aberto."})
    return RegistroAcesso.objects.select_related("autorizacao").get(pk=registro_id)


def historico_acessos(
    ator: Usuario, *, inicio: date | None = None, fim: date | None = None
) -> QuerySet[RegistroAcesso]:
    exigir_papel(ator, Papel.SINDICO, Papel.FUNCIONARIO)
    queryset = RegistroAcesso.objects.select_related("autorizacao", "entrada_por", "saida_por")
    if inicio is not None:
        queryset = queryset.filter(entrada_em__date__gte=inicio)
    if fim is not None:
        queryset = queryset.filter(entrada_em__date__lte=fim)
    return queryset.order_by("-entrada_em", "-id")


def visitantes_presentes(ator: Usuario) -> QuerySet[RegistroAcesso]:
    exigir_papel(ator, Papel.SINDICO, Papel.FUNCIONARIO)
    return (
        RegistroAcesso.objects.filter(saida_em__isnull=True)
        .select_related("autorizacao", "entrada_por")
        .order_by("-entrada_em", "-id")
    )
