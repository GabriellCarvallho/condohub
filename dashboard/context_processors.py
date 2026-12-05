"""Context processor do menu; a implementação do painel pertence à parte 1G."""

from core.painel import menu_para


def menu(request):
    """Disponibiliza os itens de menu para templates autenticados."""
    if not getattr(request.user, "is_authenticated", False):
        return {"menu": []}
    try:
        itens = menu_para(request.user)
    except NotImplementedError:
        itens = []
    return {"menu": itens}
