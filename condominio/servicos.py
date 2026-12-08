from django.db import IntegrityError, transaction
from django.db.models import QuerySet

from condominio.excecoes import ApartamentoDuplicado
from condominio.models import Apartamento
from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos, NaoEncontrado
from core.permissoes import exigir_papel

TAMANHO_MAXIMO = 10  # o SQLite não respeita max_length, então o limite é checado aqui


def _normalizar(bloco: str, numero: str) -> tuple[str, str]:
    bloco = (bloco or "").strip().upper()
    numero = (numero or "").strip().upper()
    erros: dict[str, str] = {}
    if not numero:
        erros["numero"] = "Obrigatório."
    elif len(numero) > TAMANHO_MAXIMO:
        erros["numero"] = f"Use no máximo {TAMANHO_MAXIMO} caracteres."
    if len(bloco) > TAMANHO_MAXIMO:
        erros["bloco"] = f"Use no máximo {TAMANHO_MAXIMO} caracteres."
    if erros:
        raise DadosInvalidos(erros)
    return bloco, numero


def _salvar(apartamento: Apartamento) -> Apartamento:
    """Grava e transforma a violação da constraint em ApartamentoDuplicado."""
    try:
        with transaction.atomic():
            apartamento.save()
    except IntegrityError as erro:
        raise ApartamentoDuplicado(apartamento.bloco, apartamento.numero) from erro
    return apartamento


@transaction.atomic
def cadastrar_apartamento(ator: Usuario, numero: str, bloco: str = "") -> Apartamento:
    """Normaliza strip() e upper() em bloco e número.
    Concorrência: segura; a constraint do banco decide entre duas inserções simultâneas.
    Erros: PermissaoNegada (não síndico), DadosInvalidos({"numero": ...}) se vazio,
           ApartamentoDuplicado.
    """
    exigir_papel(ator, Papel.SINDICO)
    bloco, numero = _normalizar(bloco, numero)
    return _salvar(Apartamento(bloco=bloco, numero=numero))


@transaction.atomic
def atualizar_apartamento(
    ator: Usuario, apartamento_id: int, numero: str, bloco: str = ""
) -> Apartamento:
    """Concorrência: última escrita vence; a unicidade continua garantida pela constraint.
    Erros: PermissaoNegada, NaoEncontrado, ApartamentoDuplicado, DadosInvalidos.
    """
    exigir_papel(ator, Papel.SINDICO)
    bloco, numero = _normalizar(bloco, numero)
    try:
        apartamento = Apartamento.objects.get(pk=apartamento_id)
    except Apartamento.DoesNotExist as erro:
        raise NaoEncontrado("Apartamento não encontrado.") from erro
    apartamento.bloco, apartamento.numero = bloco, numero
    return _salvar(apartamento)


def listar_apartamentos(ator: Usuario) -> QuerySet[Apartamento]:
    """Só síndico (PermissaoNegada). Ordenado por bloco e número. Só leitura."""
    exigir_papel(ator, Papel.SINDICO)
    return Apartamento.objects.all()
