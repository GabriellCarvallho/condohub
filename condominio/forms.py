"""Formulários do condomínio — dono: Gabriel (2G). A validação de regra fica no serviço."""

from django import forms

from condominio.models import Apartamento


class ApartamentoForm(forms.Form):
    bloco = forms.CharField(label="Bloco", max_length=10, required=False)
    numero = forms.CharField(label="Número", max_length=10)


class _CamposMorador(forms.Form):
    nome = forms.CharField(label="Nome completo", max_length=150)
    email = forms.EmailField(label="E-mail", required=False)
    telefone = forms.CharField(label="Telefone", max_length=20, required=False)
    apartamento = forms.ModelChoiceField(
        label="Apartamento",
        queryset=Apartamento.objects.all(),
        empty_label="Selecione…",
        error_messages={"invalid_choice": "Apartamento não cadastrado."},
    )


class MoradorNovoForm(_CamposMorador):
    username = forms.CharField(label="Usuário para login", max_length=150)
    senha_inicial = forms.CharField(label="Senha inicial", widget=forms.PasswordInput, strip=False)


class MoradorEdicaoForm(_CamposMorador):
    pass
