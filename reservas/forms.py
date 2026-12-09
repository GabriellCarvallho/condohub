"""Formulários de áreas e reservas — parte 3G. Só formato; regras em reservas/servicos.py."""

from django import forms

from .models import AreaComum


class AreaForm(forms.Form):
    nome = forms.CharField(label="Nome", max_length=80)
    descricao = forms.CharField(label="Descrição (opcional)", widget=forms.Textarea, required=False)


class AreaEdicaoForm(AreaForm):
    ativa = forms.BooleanField(label="Aceita reservas", required=False)


class ReservaForm(forms.Form):
    area = forms.ModelChoiceField(
        label="Área",
        queryset=AreaComum.objects.filter(ativa=True),
        empty_label="Selecione…",
        error_messages={"invalid_choice": "Área indisponível."},
    )
    data = forms.DateField(
        label="Data",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    inicio = forms.TimeField(label="Início", widget=forms.TimeInput(attrs={"type": "time"}))
    fim = forms.TimeField(label="Término", widget=forms.TimeInput(attrs={"type": "time"}))
