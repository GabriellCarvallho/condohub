"""Views do condomínio — dono: Gabriel (2G). Só chamam serviços; a regra fica em servicos.py."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from condominio.forms import ApartamentoForm, MoradorEdicaoForm, MoradorNovoForm
from condominio.models import Apartamento
from condominio.servicos import (
    atualizar_apartamento,
    atualizar_morador,
    cadastrar_apartamento,
    cadastrar_morador,
    listar_apartamentos,
    listar_moradores,
    meu_cadastro,
    obter_morador,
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
            apartamento = cadastrar_apartamento(
                request.user, form.cleaned_data["numero"], bloco=form.cleaned_data["bloco"]
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, f"Apartamento {apartamento} cadastrado.")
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
            apartamento = atualizar_apartamento(
                request.user,
                apartamento_id,
                form.cleaned_data["numero"],
                bloco=form.cleaned_data["bloco"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, f"Apartamento {apartamento} atualizado.")
            return redirect("condominio:apartamentos")
    return render(
        request,
        "condominio/apartamento_form.html",
        {"form": form, "titulo": f"Editar apartamento {apartamento}"},
    )


# ---------------------------------------------------------------- moradores (HU01)


@login_required
def moradores(request):
    filtro = request.GET.get("apartamento", "")
    apartamento_id = int(filtro) if filtro.isdigit() else None
    contexto = {
        "moradores": listar_moradores(request.user, apartamento_id),
        "apartamentos": listar_apartamentos(request.user),
        "filtro": apartamento_id,
    }
    return render(request, "condominio/moradores.html", contexto)


@login_required
def morador_novo(request):
    exigir_papel(request.user, Papel.SINDICO)
    form = MoradorNovoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        dados = form.cleaned_data
        try:
            morador = cadastrar_morador(
                request.user,
                nome=dados["nome"],
                email=dados["email"],
                telefone=dados["telefone"],
                apartamento_id=dados["apartamento"].pk,
                username=dados["username"],
                senha_inicial=dados["senha_inicial"],
            )
        except DadosInvalidos as erro:
            # O serviço chama o campo de "senha"; no formulário ele é "senha_inicial".
            erro.erros = {
                ("senha_inicial" if campo == "senha" else campo): msg
                for campo, msg in erro.erros.items()
            }
            _adicionar_erros(form, erro)
        else:
            messages.success(request, f"Morador {morador.usuario} cadastrado.")
            return redirect("condominio:moradores")
    return render(request, "condominio/morador_form.html", {"form": form, "titulo": "Novo morador"})


@login_required
def morador_editar(request, morador_id: int):
    morador = obter_morador(request.user, morador_id)
    form = MoradorEdicaoForm(
        request.POST or None,
        initial={
            "nome": morador.usuario.first_name,
            "email": morador.usuario.email,
            "telefone": morador.usuario.telefone,
            "apartamento": morador.apartamento,
        },
    )
    if request.method == "POST" and form.is_valid():
        dados = form.cleaned_data
        try:
            atualizar_morador(
                request.user,
                morador_id,
                nome=dados["nome"],
                email=dados["email"],
                telefone=dados["telefone"],
                apartamento_id=dados["apartamento"].pk,
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, f"Morador {morador.usuario} atualizado.")
            return redirect("condominio:moradores")
    return render(
        request, "condominio/morador_form.html", {"form": form, "titulo": "Editar morador"}
    )


@login_required
def meu_cadastro_view(request):
    exigir_papel(request.user, Papel.MORADOR)
    try:
        morador = meu_cadastro(request.user)
    except NaoEncontrado:
        morador = None
    return render(request, "condominio/meu_cadastro.html", {"morador": morador})
