from django import forms


class AutorizacaoVisitaForm(forms.Form):
    nome_visitante = forms.CharField(label="Nome do visitante", max_length=120)
    data_prevista = forms.DateField(
        label="Data prevista", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
    )


class PeriodoAcessosForm(forms.Form):
    inicio = forms.DateField(
        required=False,
        label="De",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    fim = forms.DateField(
        required=False,
        label="Até",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
