from django import forms

from .models import EstadoOcorrencia, Ocorrencia


class OcorrenciaForm(forms.ModelForm):
    class Meta:
        model = Ocorrencia
        fields = ["titulo", "descricao"]
        labels = {"titulo": "Título", "descricao": "Descrição"}
        widgets = {"descricao": forms.Textarea(attrs={"rows": 6})}


class EstadoOcorrenciaForm(forms.Form):
    estado_esperado = forms.CharField(widget=forms.HiddenInput)
    novo_estado = forms.ChoiceField(choices=EstadoOcorrencia.choices, label="Novo estado")
