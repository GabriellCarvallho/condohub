from core.excecoes import DadosInvalidos


class ApartamentoDuplicado(DadosInvalidos):
    """Já existe apartamento com o mesmo bloco e número."""

    def __init__(self, bloco: str, numero: str):
        nome = f"{bloco} {numero}".strip()
        super().__init__({"__all__": f"Já existe o apartamento {nome}."})


class ApartamentoInexistente(DadosInvalidos):
    """O apartamento escolhido no cadastro de morador não existe."""

    def __init__(self):
        super().__init__({"apartamento": "Apartamento não cadastrado."})
