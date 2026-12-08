"""Views de comunicados — dono: Gabriel (2G). Só chamam serviços; a regra fica em servicos.py."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from comunicados.forms import ComunicadoForm
from comunicados.servicos import listar_comunicados, publicar_comunicado
from contas.models import Papel
from core.excecoes import DadosInvalidos
from core.permissoes import exigir_papel


@login_required
def lista(request):
    contexto = {
        "comunicados": listar_comunicados(request.user),
        "pode_publicar": request.user.papel == Papel.SINDICO,
    }
    return render(request, "comunicados/lista.html", contexto)


@login_required
def novo(request):
    exigir_papel(request.user, Papel.SINDICO)
    form = ComunicadoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            publicar_comunicado(
                request.user, form.cleaned_data["titulo"], form.cleaned_data["conteudo"]
            )
        except DadosInvalidos as erro:
            for campo, mensagem in erro.erros.items():
                form.add_error(None if campo == "__all__" else campo, mensagem)
        else:
            messages.success(request, "Comunicado publicado.")
            return redirect("comunicados:lista")
    return render(request, "comunicados/novo.html", {"form": form})
