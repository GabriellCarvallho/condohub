"""Formulários de áreas e reservas — parte 3G. Só formato; regras em reservas/servicos.py."""

from django import forms


class AreaForm(forms.Form):
    nome = forms.CharField(label="Nome", max_length=80)
    descricao = forms.CharField(label="Descrição (opcional)", widget=forms.Textarea, required=False)


class AreaEdicaoForm(AreaForm):
    ativa = forms.BooleanField(label="Aceita reservas", required=False)
