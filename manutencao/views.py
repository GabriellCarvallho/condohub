from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from core.excecoes import DadosInvalidos

from .forms import ServicoForm
from .servicos import (
    atualizar_servico,
    listar_servicos,
    obter_servico,
    registrar_servico,
    verificar_acesso_novo,
)


def _adicionar_erros(form, erro: DadosInvalidos):
    for campo, mensagem in erro.erros.items():
        form.add_error(None if campo == "__all__" else campo, mensagem)


@login_required
def lista(request):
    servicos = listar_servicos(request.user, request.GET.get("situacao"))
    return render(request, "manutencao/lista.html", {"servicos": servicos})


@login_required
def novo(request):
    verificar_acesso_novo(request.user)
    form = ServicoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            registrar_servico(
                request.user,
                form.cleaned_data["descricao"],
                form.cleaned_data["data"],
                form.cleaned_data["situacao"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, "Serviço registrado.")
            return redirect("manutencao:lista")
    return render(request, "manutencao/novo.html", {"form": form})


@login_required
def detalhe(request, servico_id):
    servico = obter_servico(request.user, servico_id)
    form = ServicoForm(request.POST or None, instance=servico)
    if request.method == "POST" and form.is_valid():
        try:
            atualizar_servico(
                request.user,
                servico_id,
                descricao=form.cleaned_data["descricao"],
                data=form.cleaned_data["data"],
                situacao=form.cleaned_data["situacao"],
            )
        except DadosInvalidos as erro:
            _adicionar_erros(form, erro)
        else:
            messages.success(request, "Serviço atualizado.")
            return redirect("manutencao:detalhe", servico_id=servico_id)
    return render(request, "manutencao/detalhe.html", {"servico": servico, "form": form})
