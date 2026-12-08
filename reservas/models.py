"""Áreas comuns e reservas — parte 3G (Gabriel)."""

from django.db import models

from contas.models import Usuario


class AreaComum(models.Model):
    """Espaço compartilhado que pode ser reservado (salão de festas, churrasqueira…).

    Desativar uma área impede novas reservas, mas mantém as já feitas.
    """

    nome = models.CharField(max_length=80)
    # Nome em minúsculas pelo Python (casefold), que entende acentos: "SALÃO" == "salão".
    # O LOWER() do SQLite só converte letras sem acento, por isso a chave é calculada aqui.
    chave = models.CharField(max_length=80, unique=True, editable=False)
    descricao = models.TextField(blank=True)
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "área comum"
        verbose_name_plural = "áreas comuns"

    def __str__(self) -> str:
        return self.nome

    def save(self, *args, **kwargs):
        self.chave = self.chave_de(self.nome)
        if kwargs.get("update_fields") is not None and "nome" in kwargs["update_fields"]:
            kwargs["update_fields"] = {*kwargs["update_fields"], "chave"}
        super().save(*args, **kwargs)

    @staticmethod
    def chave_de(nome: str) -> str:
        return " ".join(nome.split()).casefold()


class Reserva(models.Model):
    """Uso de uma área por um morador numa data, de `inicio` até `fim` (HU05).

    Toda reserva gravada já está CONFIRMADA: a confirmação é automática (RAD §4.3).
    O intervalo é semiaberto [inicio, fim): uma reserva que termina às 12:00 não conflita
    com outra que começa às 12:00.
    """

    area = models.ForeignKey(AreaComum, on_delete=models.PROTECT, related_name="reservas")
    morador = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="reservas")
    data = models.DateField()
    inicio = models.TimeField()
    fim = models.TimeField()
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data", "inicio"]
        indexes = [models.Index(fields=["area", "data"], name="reserva_area_data_idx")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fim__gt=models.F("inicio")), name="reserva_fim_depois_do_inicio"
            )
        ]

    def __str__(self) -> str:
        return f"{self.area} · {self.data:%d/%m/%Y} {self.inicio:%H:%M}–{self.fim:%H:%M}"
