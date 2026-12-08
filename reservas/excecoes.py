"""Erros do módulo de reservas — parte 3G."""

from core.excecoes import DadosInvalidos


class IntervaloInvalido(DadosInvalidos):
    """Término não é depois do início (HU05.5), ou o horário já passou."""


class ConflitoDeHorario(DadosInvalidos):
    """Já existe reserva na mesma área com horário sobreposto (HU05.4, RAD §4.3)."""


class AreaIndisponivel(DadosInvalidos):
    """A área está desativada e não aceita novas reservas."""
