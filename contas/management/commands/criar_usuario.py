from getpass import getpass

from django.core.management.base import BaseCommand, CommandError

from contas.models import Papel
from contas.servicos import criar_usuario
from core.excecoes import DadosInvalidos


class Command(BaseCommand):
    help = "Cria um usuário com papel (síndico, funcionário ou morador)."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--papel", required=True, choices=Papel.values)
        parser.add_argument("--nome", default="")
        parser.add_argument("--email", default="")
        parser.add_argument("--senha", help="Se omitida, é pedida no terminal.")

    def handle(self, *args, **opcoes):
        senha = opcoes["senha"] or getpass("Senha: ")
        try:
            usuario = criar_usuario(
                opcoes["username"],
                senha,
                opcoes["papel"],
                nome=opcoes["nome"],
                email=opcoes["email"],
            )
        except DadosInvalidos as erro:
            mensagens = "; ".join(f"{campo}: {msg}" for campo, msg in erro.erros.items())
            raise CommandError(mensagens) from erro
        self.stdout.write(
            self.style.SUCCESS(
                f"Usuário {usuario.username} ({usuario.get_papel_display()}) criado."
            )
        )
