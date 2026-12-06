from core.painel import menu_para


def menu(request):
    """Injeta `menu` (itens visíveis ao papel do usuário) em todo template."""
    return {"menu": menu_para(request.user)}
