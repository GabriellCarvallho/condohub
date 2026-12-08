from django import forms


class ComunicadoForm(forms.Form):
    titulo = forms.CharField(label="Título", max_length=150)
    conteudo = forms.CharField(label="Conteúdo", widget=forms.Textarea)
