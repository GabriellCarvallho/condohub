"""Telas de áreas comuns e reservas — parte 3G."""

from django.contrib import messages
from django.shortcuts import redirect
from django.views.generic import FormView, TemplateView

from contas.models import Papel
from core.excecoes import DadosInvalidos
from core.permissoes import PapelRequeridoMixin

from . import servicos
from .forms import AreaEdicaoForm, AreaForm


def _aplicar_erros(form, erro: DadosInvalidos) -> None:
    """Leva os erros do serviço para o campo certo do formulário ("__all__" = erro geral)."""
    for campo, mensagem in erro.erros.items():
        form.add_error(campo if campo in form.fields else None, mensagem)


# ---------------------------------------------------------------- áreas comuns


class AreaListaView(PapelRequeridoMixin, TemplateView):
    papeis_permitidos = servicos.TODOS
    template_name = "reservas/areas.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        usuario = self.request.user
        contexto["areas"] = servicos.listar_areas(usuario, apenas_ativas=False)
        contexto["eh_sindico"] = usuario.papel == Papel.SINDICO
        contexto["eh_morador"] = usuario.papel == Papel.MORADOR
        return contexto


class AreaNovaView(PapelRequeridoMixin, FormView):
    papeis_permitidos = (Papel.SINDICO,)
    template_name = "reservas/area_form.html"
    form_class = AreaForm
    extra_context = {"titulo": "Nova área comum"}

    def form_valid(self, form):
        try:
            area = servicos.cadastrar_area(
                self.request.user, form.cleaned_data["nome"], form.cleaned_data["descricao"]
            )
        except DadosInvalidos as erro:
            _aplicar_erros(form, erro)
            return self.form_invalid(form)
        messages.success(self.request, f"Área “{area}” cadastrada.")
        return redirect("reservas:areas")


class AreaEditarView(PapelRequeridoMixin, FormView):
    papeis_permitidos = (Papel.SINDICO,)
    template_name = "reservas/area_form.html"
    form_class = AreaEdicaoForm
    extra_context = {"titulo": "Editar área comum"}

    def get_initial(self):
        area = servicos.obter_area(self.request.user, self.kwargs["pk"])
        return {"nome": area.nome, "descricao": area.descricao, "ativa": area.ativa}

    def form_valid(self, form):
        try:
            area = servicos.atualizar_area(
                self.request.user, self.kwargs["pk"], **form.cleaned_data
            )
        except DadosInvalidos as erro:
            _aplicar_erros(form, erro)
            return self.form_invalid(form)
        messages.success(self.request, f"Área “{area}” atualizada.")
        return redirect("reservas:areas")
