from django import forms

from .models import ServicoManutencao


class ServicoForm(forms.ModelForm):
    class Meta:
        model = ServicoManutencao
        fields = ["descricao", "data", "situacao"]
        widgets = {
            "descricao": forms.Textarea(attrs={"rows": 6}),
            "data": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }
        labels = {"descricao": "Descrição", "data": "Data", "situacao": "Situação"}
        localized_fields = []
