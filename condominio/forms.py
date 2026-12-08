"""Formulários do condomínio — dono: Gabriel (2G). A validação de regra fica no serviço."""

from django import forms


class ApartamentoForm(forms.Form):
    bloco = forms.CharField(label="Bloco", max_length=10, required=False)
    numero = forms.CharField(label="Número", max_length=10)
