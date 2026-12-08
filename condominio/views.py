"""Views do condomínio — dono: Gabriel (2G). Só chamam serviços; a regra fica em servicos.py."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from condominio.forms import ApartamentoForm
from condominio.models import Apartamento
from condominio.servicos import (
    atualizar_apartamento,
    cadastrar_apartamento,
    listar_apartamentos,
)
from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado
from core.permissoes import exigir_papel


def _adicionar_erros(form, erro: DadosInvalidos) -> None:
    for campo, mensagem in erro.erros.items():
        form.add_error(None if campo == "__all__" else campo, mensagem)


@login_required
def apartamentos(request):
    lista = listar_apartamentos(request.user)
    return render(request, "condominio/apartamentos.html", {"apartamentos": lista})


@login_required
def apartamento_novo(request):
    exigir_papel(request.user, Papel.SINDICO)
    form = ApartamentoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            cadastrar_apartamento(
                request.user, form.cleaned_data["numero"], bloco=form.cleaned_data["bloco"]
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            return redirect("condominio:apartamentos")
    return render(
        request, "condominio/apartamento_form.html", {"form": form, "titulo": "Novo apartamento"}
    )


@login_required
def apartamento_editar(request, apartamento_id: int):
    exigir_papel(request.user, Papel.SINDICO)
    try:
        apartamento = Apartamento.objects.get(pk=apartamento_id)
    except Apartamento.DoesNotExist as erro:
        raise NaoEncontrado("Apartamento não encontrado.") from erro
    form = ApartamentoForm(
        request.POST or None,
        initial={"bloco": apartamento.bloco, "numero": apartamento.numero},
    )
    if request.method == "POST" and form.is_valid():
        try:
            atualizar_apartamento(
                request.user,
                apartamento_id,
                form.cleaned_data["numero"],
                bloco=form.cleaned_data["bloco"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            return redirect("condominio:apartamentos")
    return render(
        request,
        "condominio/apartamento_form.html",
        {"form": form, "titulo": f"Editar apartamento {apartamento}"},
    )
