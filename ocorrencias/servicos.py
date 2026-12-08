from django.db.models import QuerySet
from django.utils import timezone

from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos, NaoEncontrado
from core.permissoes import exigir_papel

from .excecoes import TransicaoInvalida
from .models import TRANSICOES, EstadoOcorrencia, Ocorrencia


def verificar_acesso_nova(ator: Usuario) -> None:
    """Valida o acesso à tela de novo registro sem gravar uma ocorrência."""
    exigir_papel(ator, Papel.MORADOR)


def registrar_ocorrencia(ator: Usuario, titulo: str, descricao: str) -> Ocorrencia:
    """Cria uma ocorrência aberta para o morador autenticado."""
    exigir_papel(ator, Papel.MORADOR)
    titulo = titulo.strip()
    descricao = descricao.strip()
    erros = {}
    if not titulo:
        erros["titulo"] = "Obrigatório."
    if not descricao:
        erros["descricao"] = "Obrigatório."
    if erros:
        raise DadosInvalidos(erros)
    return Ocorrencia.objects.create(
        titulo=titulo,
        descricao=descricao,
        autor=ator,
        estado=EstadoOcorrencia.ABERTA,
    )


def listar_ocorrencias(ator: Usuario, estado: str | None = None) -> QuerySet[Ocorrencia]:
    """Lista ocorrências respeitando a privacidade do morador."""
    exigir_papel(ator, Papel.MORADOR, Papel.SINDICO, Papel.FUNCIONARIO)
    queryset = Ocorrencia.objects.select_related("autor").order_by("-aberta_em", "-id")
    if ator.papel == Papel.MORADOR:
        queryset = queryset.filter(autor=ator)
    if estado in EstadoOcorrencia.values:
        queryset = queryset.filter(estado=estado)
    return queryset


def obter_ocorrencia(ator: Usuario, ocorrencia_id: int) -> Ocorrencia:
    """Obtém uma ocorrência; o morador só pode acessar as próprias."""
    exigir_papel(ator, Papel.MORADOR, Papel.SINDICO, Papel.FUNCIONARIO)
    filtros = {"pk": ocorrencia_id}
    if ator.papel == Papel.MORADOR:
        filtros["autor"] = ator
    try:
        return Ocorrencia.objects.select_related("autor").get(**filtros)
    except Ocorrencia.DoesNotExist as erro:
        raise NaoEncontrado("Ocorrência não encontrada.") from erro


def alterar_estado(
    ator: Usuario,
    ocorrencia_id: int,
    novo_estado: str,
    estado_esperado: str,
) -> Ocorrencia:
    """Altera o estado com compare-and-set para impedir atualização perdida."""
    exigir_papel(ator, Papel.SINDICO)
    if novo_estado not in EstadoOcorrencia.values:
        raise TransicaoInvalida({"estado": "Estado inválido."})
    if estado_esperado not in EstadoOcorrencia.values:
        raise TransicaoInvalida({"estado": "Estado esperado inválido."})
    if novo_estado not in TRANSICOES[estado_esperado]:
        raise TransicaoInvalida(
            {"estado": f"Não é possível ir de {estado_esperado} para {novo_estado}."}
        )
    if not Ocorrencia.objects.filter(pk=ocorrencia_id).exists():
        raise NaoEncontrado("Ocorrência não encontrada.")
    atualizadas = Ocorrencia.objects.filter(pk=ocorrencia_id, estado=estado_esperado).update(
        estado=novo_estado, atualizada_em=timezone.now()
    )
    if not atualizadas:
        raise TransicaoInvalida({"estado": "Ocorrência alterada por outra pessoa."})
    return Ocorrencia.objects.select_related("autor").get(pk=ocorrencia_id)
