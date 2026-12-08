from django.conf import settings
from django.db import models


class Apartamento(models.Model):
    # "" = sem bloco. NUNCA NULL: com NULL a unicidade (bloco, numero) deixaria passar duplicados.
    bloco = models.CharField(max_length=10, blank=True, default="")
    numero = models.CharField(max_length=10)

    class Meta:
        ordering = ["bloco", "numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["bloco", "numero"], name="apartamento_bloco_numero_unico"
            )
        ]

    def __str__(self) -> str:
        return f"{self.bloco} {self.numero}".strip()


class Morador(models.Model):
    """Vínculo entre uma conta com papel MORADOR e o seu apartamento (HU01).

    Nome, e-mail e telefone ficam na conta (Usuario); aqui fica só o vínculo.
    PROTECT: não se apaga uma conta ou um apartamento que tenha morador vinculado.
    """

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="morador"
    )
    apartamento = models.ForeignKey(Apartamento, on_delete=models.PROTECT, related_name="moradores")

    class Meta:
        ordering = ["apartamento__bloco", "apartamento__numero", "usuario__first_name"]

    def __str__(self) -> str:
        return f"{self.usuario} ({self.apartamento})"
