from core.excecoes import DadosInvalidos


class AutorizacaoInvalida(DadosInvalidos):
    pass


class EntradaNaoPermitida(DadosInvalidos):
    pass


class EntradaJaAberta(DadosInvalidos):
    pass


class SaidaSemEntrada(DadosInvalidos):
    pass
