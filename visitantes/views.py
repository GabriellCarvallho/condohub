from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from core.excecoes import DadosInvalidos

from .forms import AutorizacaoVisitaForm, PeriodoAcessosForm
from .servicos import (
    autorizar_visitante,
    historico_acessos,
    listar_autorizacoes,
    registrar_entrada,
    registrar_saida,
    verificar_acesso_autorizacao,
    verificar_acesso_entrada_saida,
    visitantes_presentes,
)


def _adicionar_erros(form, erro: DadosInvalidos) -> None:
    for campo, mensagem in erro.erros.items():
        form.add_error(None if campo == "__all__" else campo, mensagem)


def _data_parametro(valor: str | None) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


@login_required
def autorizacoes(request):
    autorizacoes_lista = listar_autorizacoes(request.user, _data_parametro(request.GET.get("data")))
    return render(
        request,
        "visitantes/autorizacoes.html",
        {"autorizacoes": autorizacoes_lista},
    )


@login_required
def autorizacao_nova(request):
    verificar_acesso_autorizacao(request.user)
    form = AutorizacaoVisitaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            autorizar_visitante(
                request.user,
                form.cleaned_data["nome_visitante"],
                form.cleaned_data["data_prevista"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, "Visitante autorizado.")
            return redirect("visitantes:autorizacoes")
    return render(request, "visitantes/autorizacao_nova.html", {"form": form})


@login_required
def entrada(request, autorizacao_id):
    verificar_acesso_entrada_saida(request.user)
    if request.method == "POST":
        try:
            registrar_entrada(request.user, autorizacao_id)
        except DadosInvalidos as erro:
            return render(
                request,
                "visitantes/erro_operacao.html",
                {"erros": erro.erros, "titulo": "Registrar entrada"},
                status=400,
            )
        messages.success(request, "Entrada registrada.")
        return redirect("visitantes:autorizacoes")
    return render(
        request,
        "visitantes/confirmar_operacao.html",
        {"titulo": "Registrar entrada", "acao": "entrada"},
    )


@login_required
def saida(request, registro_id):
    verificar_acesso_entrada_saida(request.user)
    if request.method == "POST":
        try:
            registrar_saida(request.user, registro_id)
        except DadosInvalidos as erro:
            return render(
                request,
                "visitantes/erro_operacao.html",
                {"erros": erro.erros, "titulo": "Registrar saída"},
                status=400,
            )
        messages.success(request, "Saída registrada.")
        return redirect("visitantes:presentes")
    return render(
        request,
        "visitantes/confirmar_operacao.html",
        {"titulo": "Registrar saída", "acao": "saida"},
    )


@login_required
def historico(request):
    form = PeriodoAcessosForm(request.GET or None)
    if form.is_valid():
        inicio = form.cleaned_data.get("inicio")
        fim = form.cleaned_data.get("fim")
    else:
        inicio = fim = None
    acessos = historico_acessos(request.user, inicio=inicio, fim=fim)
    return render(
        request,
        "visitantes/historico.html",
        {"acessos": acessos, "form": form},
    )


@login_required
def presentes(request):
    acessos = visitantes_presentes(request.user)
    return render(request, "visitantes/presentes.html", {"acessos": acessos})
