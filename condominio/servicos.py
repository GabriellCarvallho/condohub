from django.db import IntegrityError, transaction
from django.db.models import Count, QuerySet

from condominio.excecoes import ApartamentoDuplicado, ApartamentoInexistente
from condominio.models import Apartamento, Morador
from contas.models import Papel, Usuario
from contas.servicos import criar_usuario
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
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


def obter_apartamento(ator: Usuario, apartamento_id: int) -> Apartamento:
    """Só síndico. Erros: PermissaoNegada, NaoEncontrado (inexistente ou id inválido)."""
    exigir_papel(ator, Papel.SINDICO)
    try:
        return Apartamento.objects.get(pk=apartamento_id)
    except (Apartamento.DoesNotExist, ValueError, TypeError) as erro:
        raise NaoEncontrado("Apartamento não encontrado.") from erro


def listar_apartamentos(ator: Usuario) -> QuerySet[Apartamento]:
    """Só síndico (PermissaoNegada). Ordenado por bloco e número, com `total_moradores`.
    Só leitura."""
    exigir_papel(ator, Papel.SINDICO)
    # Consultas com agregação ignoram o Meta.ordering, então a ordem é explícita.
    return Apartamento.objects.annotate(total_moradores=Count("moradores")).order_by(
        "bloco", "numero"
    )


# ---------------------------------------------------------------- moradores


def _validar_nome(nome: str, erros: dict[str, str]) -> str:
    nome = (nome or "").strip()
    if not nome:
        erros["nome"] = "Obrigatório."
    elif len(nome) > 150:
        erros["nome"] = "Use no máximo 150 caracteres."
    return nome


def cadastrar_morador(
    ator: Usuario,
    *,
    nome: str,
    email: str,
    telefone: str,
    apartamento_id: int,
    username: str,
    senha_inicial: str,
) -> Morador:
    """Cria a conta do morador (papel MORADOR) e o vínculo com o apartamento (HU01).

    A conta e o vínculo são gravados na MESMA transação: se qualquer parte falhar,
    nenhuma das duas fica no banco.
    Bloqueia: sim. Concorrência: segura (username único e chave estrangeira no banco).
    Erros: PermissaoNegada (não síndico, HU01.4), ApartamentoInexistente (HU01.3, também
           traz o erro de nome, se houver), DadosInvalidos (nome vazio ou longo, username
           vazio ou repetido, senha fraca).
    Encerramento: atômica.
    """
    exigir_papel(ator, Papel.SINDICO)
    erros: dict[str, str] = {}
    nome = _validar_nome(nome, erros)
    apartamento = Apartamento.objects.filter(pk=apartamento_id).first()
    if apartamento is None:
        erro = ApartamentoInexistente()
        erro.erros.update(erros)
        raise erro
    if erros:
        raise DadosInvalidos(erros)
    with transaction.atomic():
        usuario = criar_usuario(
            username, senha_inicial, Papel.MORADOR, nome=nome, email=email, telefone=telefone
        )
        return Morador.objects.create(usuario=usuario, apartamento=apartamento)


def obter_morador(ator: Usuario, morador_id: int) -> Morador:
    """Só síndico. Erros: PermissaoNegada, NaoEncontrado."""
    exigir_papel(ator, Papel.SINDICO)
    try:
        return Morador.objects.select_related("usuario", "apartamento").get(pk=morador_id)
    except (Morador.DoesNotExist, ValueError, TypeError) as erro:
        raise NaoEncontrado("Morador não encontrado.") from erro


def atualizar_morador(
    ator: Usuario,
    morador_id: int,
    *,
    nome: str | None = None,
    email: str | None = None,
    telefone: str | None = None,
    apartamento_id: int | None = None,
) -> Morador:
    """Atualiza contato e/ou apartamento do morador. None = não altera.

    Não muda username nem senha. Concorrência: última escrita vence.
    Erros: PermissaoNegada, NaoEncontrado, ApartamentoInexistente, DadosInvalidos.
    """
    exigir_papel(ator, Papel.SINDICO)
    morador = obter_morador(ator, morador_id)
    usuario = morador.usuario
    erros: dict[str, str] = {}
    if nome is not None:
        usuario.first_name = _validar_nome(nome, erros)
    if erros:
        raise DadosInvalidos(erros)
    if apartamento_id is not None:
        apartamento = Apartamento.objects.filter(pk=apartamento_id).first()
        if apartamento is None:
            raise ApartamentoInexistente()
        morador.apartamento = apartamento
    if email is not None:
        usuario.email = email.strip()
    if telefone is not None:
        usuario.telefone = telefone.strip()
    with transaction.atomic():
        usuario.save(update_fields=["first_name", "email", "telefone"])
        morador.save(update_fields=["apartamento"])
    return morador


def listar_moradores(ator: Usuario, apartamento_id: int | None = None) -> QuerySet[Morador]:
    """Só síndico. Filtra por apartamento quando informado. Só leitura."""
    exigir_papel(ator, Papel.SINDICO)
    moradores = Morador.objects.select_related("usuario", "apartamento")
    if apartamento_id is not None:
        moradores = moradores.filter(apartamento_id=apartamento_id)
    return moradores


def meu_cadastro(usuario: Usuario) -> Morador:
    """O vínculo do próprio morador logado (RAD §2.3). Nunca o de outro morador.

    Erros: PermissaoNegada se não for morador; NaoEncontrado se a conta não tiver vínculo.
    """
    exigir_papel(usuario, Papel.MORADOR)
    try:
        return Morador.objects.select_related("usuario", "apartamento").get(usuario=usuario)
    except Morador.DoesNotExist as erro:
        raise NaoEncontrado("Sua conta ainda não está vinculada a um apartamento.") from erro


def apartamento_do_morador(usuario: Usuario) -> Apartamento:
    """CONTRATO USADO PELA 3F (visitantes). Congelado: mudar exige acordo da dupla.

    Devolve o apartamento vinculado ao morador. Visitantes usa para vincular a autorização
    ao apartamento sem confiar no formulário (HU09.2, HU09.4).
    Bloqueia: sim (1 SELECT). Concorrência: só leitura, segura.
    Erros: PermissaoNegada se o usuário não é morador (inclusive anônimo ou inativo);
           NaoEncontrado se o morador não tem vínculo.
    Encerramento: sem efeito.
    """
    if getattr(usuario, "papel", None) != Papel.MORADOR:
        raise PermissaoNegada("Apenas moradores têm apartamento vinculado.")
    return meu_cadastro(usuario).apartamento
