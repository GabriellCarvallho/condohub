# Create your models here.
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
