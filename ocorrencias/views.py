from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from core.excecoes import DadosInvalidos

from .forms import EstadoOcorrenciaForm, OcorrenciaForm
from .servicos import (
    alterar_estado,
    listar_ocorrencias,
    obter_ocorrencia,
    registrar_ocorrencia,
    verificar_acesso_nova,
)


def _adicionar_erros(form, erro: DadosInvalidos):
    for campo, mensagem in erro.erros.items():
        form.add_error(None if campo == "__all__" else campo, mensagem)


@login_required
def lista(request):
    ocorrencias = listar_ocorrencias(request.user, request.GET.get("estado"))
    return render(request, "ocorrencias/lista.html", {"ocorrencias": ocorrencias})


@login_required
def nova(request):
    verificar_acesso_nova(request.user)
    form = OcorrenciaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            registrar_ocorrencia(
                request.user,
                form.cleaned_data["titulo"],
                form.cleaned_data["descricao"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, "Ocorrência registrada.")
            return redirect("ocorrencias:lista")
    return render(request, "ocorrencias/nova.html", {"form": form})


@login_required
def detalhe(request, ocorrencia_id):
    ocorrencia = obter_ocorrencia(request.user, ocorrencia_id)
    form = EstadoOcorrenciaForm(
        request.POST or None,
        initial={"estado_esperado": ocorrencia.estado, "novo_estado": ocorrencia.estado},
    )
    if request.method == "POST" and form.is_valid():
        try:
            ocorrencia = alterar_estado(
                request.user,
                ocorrencia_id,
                form.cleaned_data["novo_estado"],
                form.cleaned_data["estado_esperado"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, f"Situação alterada para {ocorrencia.get_estado_display()}.")
            return redirect("ocorrencias:detalhe", ocorrencia_id=ocorrencia.pk)
    return render(
        request,
        "ocorrencias/detalhe.html",
        {"ocorrencia": ocorrencia, "form": form},
    )
