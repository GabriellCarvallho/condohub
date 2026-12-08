from datetime import date

from django.db.models import QuerySet

from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos, NaoEncontrado
from core.permissoes import exigir_papel

from .models import ServicoManutencao, SituacaoServico


def _validar(descricao: str | None, situacao: str | None) -> dict[str, str]:
    erros = {}
    if descricao is not None and not descricao.strip():
        erros["descricao"] = "Obrigatório."
    if situacao is not None and situacao not in SituacaoServico.values:
        erros["situacao"] = "Situação inválida."
    return erros


def verificar_acesso_novo(ator: Usuario) -> None:
    """Valida o acesso à tela de novo serviço sem gravar um serviço."""
    exigir_papel(ator, Papel.FUNCIONARIO)


def registrar_servico(
    ator: Usuario,
    descricao: str,
    data: date,
    situacao: str = SituacaoServico.PENDENTE,
) -> ServicoManutencao:
    """Registra serviço sob responsabilidade do funcionário autenticado."""
    exigir_papel(ator, Papel.FUNCIONARIO)
    erros = _validar(descricao, situacao)
    if erros:
        raise DadosInvalidos(erros)
    return ServicoManutencao.objects.create(
        descricao=descricao.strip(), data=data, situacao=situacao, responsavel=ator
    )


def atualizar_servico(
    ator: Usuario,
    servico_id: int,
    *,
    descricao: str | None = None,
    data: date | None = None,
    situacao: str | None = None,
) -> ServicoManutencao:
    """Atualiza serviço; qualquer funcionário pode atualizar qualquer serviço."""
    exigir_papel(ator, Papel.FUNCIONARIO)
    try:
        servico = ServicoManutencao.objects.get(pk=servico_id)
    except ServicoManutencao.DoesNotExist as erro:
        raise NaoEncontrado("Serviço não encontrado.") from erro
    erros = _validar(descricao, situacao)
    if erros:
        raise DadosInvalidos(erros)
    campos = []
    if descricao is not None:
        servico.descricao = descricao.strip()
        campos.append("descricao")
    if data is not None:
        servico.data = data
        campos.append("data")
    if situacao is not None:
        servico.situacao = situacao
        campos.append("situacao")
    if campos:
        campos.append("atualizado_em")
        servico.save(update_fields=campos)
    return servico


def listar_servicos(ator: Usuario, situacao: str | None = None) -> QuerySet[ServicoManutencao]:
    """Lista serviços para síndico e funcionário, filtrando situações válidas."""
    exigir_papel(ator, Papel.SINDICO, Papel.FUNCIONARIO)
    queryset = ServicoManutencao.objects.select_related("responsavel").order_by("-data", "-id")
    if situacao in SituacaoServico.values:
        queryset = queryset.filter(situacao=situacao)
    return queryset


def obter_servico(ator: Usuario, servico_id: int) -> ServicoManutencao:
    """Obtém um serviço para síndico ou funcionário."""
    exigir_papel(ator, Papel.SINDICO, Papel.FUNCIONARIO)
    try:
        return ServicoManutencao.objects.select_related("responsavel").get(pk=servico_id)
    except ServicoManutencao.DoesNotExist as erro:
        raise NaoEncontrado("Serviço não encontrado.") from erro
