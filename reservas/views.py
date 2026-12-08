"""Telas de áreas comuns e reservas — parte 3G."""

from datetime import date

from django.contrib import messages
from django.shortcuts import redirect
from django.views.generic import FormView, TemplateView

from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado
from core.permissoes import PapelRequeridoMixin

from . import servicos
from .forms import AreaEdicaoForm, AreaForm, ReservaForm


def _aplicar_erros(form, erro: DadosInvalidos) -> None:
    """Leva os erros do serviço para o campo certo do formulário ("__all__" = erro geral)."""
    for campo, mensagem in erro.erros.items():
        form.add_error(campo if campo in form.fields else None, mensagem)


def _inteiro(valor) -> int | None:
    return int(valor) if valor and str(valor).isdigit() else None


def _data(valor) -> date | None:
    try:
        return date.fromisoformat(valor) if valor else None
    except ValueError:
        return None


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


# ---------------------------------------------------------------- reservas


class ReservaNovaView(PapelRequeridoMixin, FormView):
    papeis_permitidos = (Papel.MORADOR,)
    template_name = "reservas/reserva_form.html"
    form_class = ReservaForm

    def get_initial(self):
        return {
            "area": _inteiro(self.request.GET.get("area")),
            "data": _data(self.request.GET.get("data")),
        }

    def get_context_data(self, **kwargs):
        """Com área e data escolhidas, mostra os horários já ocupados naquele dia."""
        contexto = super().get_context_data(**kwargs)
        form = contexto["form"]
        area_id = _inteiro(form["area"].value())
        dia = _data(str(form["data"].value() or ""))
        contexto["ocupados"] = None
        if area_id and dia:
            try:
                contexto["ocupados"] = servicos.horarios_ocupados(self.request.user, area_id, dia)
            except NaoEncontrado:
                pass
        return contexto

    def form_valid(self, form):
        dados = form.cleaned_data
        try:
            reserva = servicos.reservar(
                self.request.user, dados["area"].pk, dados["data"], dados["inicio"], dados["fim"]
            )
        except DadosInvalidos as erro:
            _aplicar_erros(form, erro)
            return self.form_invalid(form)
        messages.success(self.request, f"Reserva confirmada: {reserva}.")
        return redirect("reservas:minhas")


class MinhasReservasView(PapelRequeridoMixin, TemplateView):
    papeis_permitidos = (Papel.MORADOR,)
    template_name = "reservas/minhas.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["reservas"] = servicos.listar_reservas(self.request.user)
        return contexto


class TodasReservasView(PapelRequeridoMixin, TemplateView):
    papeis_permitidos = (Papel.SINDICO,)
    template_name = "reservas/todas.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        area_id = _inteiro(self.request.GET.get("area"))
        dia = _data(self.request.GET.get("data"))
        contexto["reservas"] = servicos.listar_reservas(
            self.request.user, area_id=area_id, data=dia
        )
        contexto["areas"] = servicos.listar_areas(self.request.user, apenas_ativas=False)
        contexto["filtro_area"], contexto["filtro_data"] = area_id, dia
        return contexto
