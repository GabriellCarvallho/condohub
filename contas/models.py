"""Dono: dupla (Rodada 0). Mudança exige acordo dos dois."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Papel(models.TextChoices):
    SINDICO = "SINDICO", "Síndico"
    FUNCIONARIO = "FUNCIONARIO", "Funcionário"
    MORADOR = "MORADOR", "Morador"


class Usuario(AbstractUser):
    """Usuário autenticável com exatamente um papel (RAD §2, §4.1)."""

    papel = models.CharField(max_length=12, choices=Papel.choices)
    telefone = models.CharField(max_length=20, blank=True)

    def __str__(self) -> str:
        return self.get_full_name() or self.username
