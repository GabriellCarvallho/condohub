"""Regras de comunicados — parte 2G (Gabriel). Todas: Bloqueia: sim (banco)."""

from django.db import transaction
from django.db.models import QuerySet

from comunicados.models import Comunicado
from contas.models import Papel, Usuario
from core.excecoes import DadosInvalidos
from core.permissoes import exigir_papel

TODOS = (Papel.SINDICO, Papel.FUNCIONARIO, Papel.MORADOR)


def publicar_comunicado(ator: Usuario, titulo: str, conteudo: str) -> Comunicado:
    """Publica na hora, com a data e hora atuais (HU06.1, HU06.2).

    Concorrência: segura (só INSERT). Encerramento: atômica.
    Erros: PermissaoNegada (não síndico, HU06.5), DadosInvalidos (título ou conteúdo vazio,
           título com mais de 150 caracteres).
    """
    exigir_papel(ator, Papel.SINDICO)
    titulo, conteudo = (titulo or "").strip(), (conteudo or "").strip()
    erros: dict[str, str] = {}
    if not titulo:
        erros["titulo"] = "Obrigatório."
    elif len(titulo) > 150:
        erros["titulo"] = "Use no máximo 150 caracteres."
    if not conteudo:
        erros["conteudo"] = "Obrigatório."
    if erros:
        raise DadosInvalidos(erros)
    with transaction.atomic():
        return Comunicado.objects.create(titulo=titulo, conteudo=conteudo, autor=ator)


def listar_comunicados(ator: Usuario) -> QuerySet[Comunicado]:
    """Todos os papéis autenticados leem; mais recentes primeiro (HU06.3, HU06.4). Só leitura.

    Erros: PermissaoNegada se anônimo ou inativo.
    """
    exigir_papel(ator, *TODOS)
    return Comunicado.objects.select_related("autor")
