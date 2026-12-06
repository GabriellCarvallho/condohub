from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from core.painel import provedores


@login_required
def inicio(request):
    indicadores = []
    for _nome, provedor in provedores():
        indicadores.extend(provedor.indicadores(request.user))
    return render(request, "dashboard/inicio.html", {"indicadores": indicadores})
