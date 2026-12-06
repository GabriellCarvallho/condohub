from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos


@transaction.atomic
def criar_usuario(
    username: str, senha: str, papel: Papel, *, nome: str = "", email: str = "", telefone: str = ""
) -> Usuario:
    """Cria conta ativa com senha validada por AUTH_PASSWORD_VALIDATORS.
    Bloqueia: sim (INSERT).
    Concorrência: segura; a unicidade do username é garantida pelo banco
                  (IntegrityError é convertido em DadosInvalidos).
    Erros: DadosInvalidos({"username": "Já existe."}), DadosInvalidos({"senha": <mensagens>}),
           DadosInvalidos({"papel": "Papel inválido."}).
    Encerramento: atômica; se cair no meio, nada é gravado.
    """
    if papel not in Papel.values:
        raise DadosInvalidos({"papel": "Papel inválido."})
    username = username.strip()
    if not username:
        raise DadosInvalidos({"username": "Obrigatório."})

    usuario = Usuario(
        username=username, papel=papel, first_name=nome, email=email, telefone=telefone
    )
    try:
        validate_password(senha, user=usuario)
    except ValidationError as erro:
        raise DadosInvalidos({"senha": " ".join(erro.messages)}) from erro

    usuario.set_password(senha)
    try:
        with transaction.atomic():
            usuario.save()
    except IntegrityError as erro:
        raise DadosInvalidos({"username": "Já existe."}) from erro
    return usuario
