from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from comunicados.models import Comunicado
from condominio.models import Apartamento, Morador
from contas.models import Papel, Usuario
from manutencao.models import ServicoManutencao, SituacaoServico
from ocorrencias.models import EstadoOcorrencia, Ocorrencia
from reservas.models import AreaComum, Reserva
from visitantes.models import AutorizacaoVisita, RegistroAcesso

SENHA_DEMO = "CondoHub123!"


class Command(BaseCommand):
    help = "Cria ou atualiza os dados demonstrativos do CondoHub de forma idempotente."

    @transaction.atomic
    def handle(self, *args, **options):
        hoje = timezone.localdate()
        agora = timezone.localtime()
        usuarios = self._usuarios()
        apartamentos = self._apartamentos(usuarios)
        areas = self._areas()
        self._comunicados(usuarios["sindico"])
        self._ocorrencias(usuarios, apartamentos)
        self._manutencao(usuarios["funcionario"])
        self._reservas(usuarios, areas, hoje)
        self._visitantes(usuarios, apartamentos, hoje, agora)
        self.stdout.write(self.style.SUCCESS("Dados de demonstração criados/atualizados."))

    def _usuario(self, username: str, papel: Papel, nome: str) -> Usuario:
        usuario, _ = Usuario.objects.get_or_create(
            username=username,
            defaults={"papel": papel, "first_name": nome, "is_active": True},
        )
        campos = []
        if usuario.papel != papel:
            usuario.papel = papel
            campos.append("papel")
        if usuario.first_name != nome:
            usuario.first_name = nome
            campos.append("first_name")
        if not usuario.is_active:
            usuario.is_active = True
            campos.append("is_active")
        if not usuario.check_password(SENHA_DEMO):
            usuario.set_password(SENHA_DEMO)
            campos.append("password")
        if campos:
            usuario.save(update_fields=campos)
        return usuario

    def _usuarios(self) -> dict[str, Usuario]:
        return {
            "sindico": self._usuario("sindico.demo", Papel.SINDICO, "Síndico Demo"),
            "funcionario": self._usuario("funcionario.demo", Papel.FUNCIONARIO, "Funcionário Demo"),
            "morador1": self._usuario("morador1.demo", Papel.MORADOR, "Morador Um"),
            "morador2": self._usuario("morador2.demo", Papel.MORADOR, "Morador Dois"),
        }

    def _apartamentos(self, usuarios: dict[str, Usuario]) -> dict[str, Apartamento]:
        apartamentos = {
            "morador1": Apartamento.objects.get_or_create(bloco="A", numero="101")[0],
            "morador2": Apartamento.objects.get_or_create(bloco="A", numero="102")[0],
        }
        for chave in ("morador1", "morador2"):
            vinculo, _ = Morador.objects.get_or_create(
                usuario=usuarios[chave], defaults={"apartamento": apartamentos[chave]}
            )
            if vinculo.apartamento_id != apartamentos[chave].pk:
                vinculo.apartamento = apartamentos[chave]
                vinculo.save(update_fields=["apartamento"])
        return apartamentos

    def _areas(self) -> dict[str, AreaComum]:
        dados = {
            "salao": ("Salão de festas", "Espaço para confraternizações."),
            "churrasqueira": ("Churrasqueira", "Área externa do condomínio."),
        }
        areas = {}
        for chave, (nome, descricao) in dados.items():
            area, _ = AreaComum.objects.get_or_create(
                chave=AreaComum.chave_de(nome),
                defaults={"nome": nome, "descricao": descricao, "ativa": True},
            )
            areas[chave] = area
        return areas

    def _comunicados(self, sindico: Usuario) -> None:
        Comunicado.objects.get_or_create(
            titulo="Assembleia de dezembro",
            defaults={
                "conteudo": "A assembleia ordinária será realizada no salão de festas.",
                "autor": sindico,
            },
        )

    def _ocorrencias(
        self, usuarios: dict[str, Usuario], apartamentos: dict[str, Apartamento]
    ) -> None:
        Ocorrencia.objects.get_or_create(
            autor=usuarios["morador1"],
            titulo="Lâmpada do corredor",
            defaults={
                "descricao": f"Solicitação do apartamento {apartamentos['morador1']}.",
                "estado": EstadoOcorrencia.ABERTA,
            },
        )
        Ocorrencia.objects.get_or_create(
            autor=usuarios["morador2"],
            titulo="Portão da garagem",
            defaults={
                "descricao": "O portão precisa de ajuste no sensor.",
                "estado": EstadoOcorrencia.EM_ANDAMENTO,
            },
        )

    def _manutencao(self, funcionario: Usuario) -> None:
        ServicoManutencao.objects.get_or_create(
            descricao="Revisão do elevador",
            defaults={
                "data": timezone.localdate(),
                "situacao": SituacaoServico.PENDENTE,
                "responsavel": funcionario,
            },
        )
        ServicoManutencao.objects.get_or_create(
            descricao="Pintura do hall",
            defaults={
                "data": timezone.localdate() - timedelta(days=1),
                "situacao": SituacaoServico.CONCLUIDO,
                "responsavel": funcionario,
            },
        )

    def _reservas(self, usuarios: dict[str, Usuario], areas: dict[str, AreaComum], hoje) -> None:
        data = hoje + timedelta(days=1)
        Reserva.objects.get_or_create(
            area=areas["salao"],
            morador=usuarios["morador1"],
            data=data,
            inicio=time(10, 0),
            fim=time(12, 0),
        )

    def _visitantes(
        self,
        usuarios: dict[str, Usuario],
        apartamentos: dict[str, Apartamento],
        hoje,
        agora,
    ) -> None:
        autorizacao = AutorizacaoVisita.objects.get_or_create(
            nome_visitante="Visitante Demo",
            data_prevista=hoje,
            apartamento=apartamentos["morador1"],
            autorizado_por=usuarios["morador1"],
        )[0]
        entrada = timezone.make_aware(datetime.combine(hoje, time(8, 0)), agora.tzinfo)
        saida = timezone.make_aware(datetime.combine(hoje, time(9, 0)), agora.tzinfo)
        RegistroAcesso.objects.get_or_create(
            autorizacao=autorizacao,
            entrada_em=entrada,
            defaults={
                "entrada_por": usuarios["funcionario"],
                "saida_em": saida,
                "saida_por": usuarios["funcionario"],
            },
        )
        presente = AutorizacaoVisita.objects.get_or_create(
            nome_visitante="Visitante Presente",
            data_prevista=hoje,
            apartamento=apartamentos["morador1"],
            autorizado_por=usuarios["morador1"],
        )[0]
        RegistroAcesso.objects.get_or_create(
            autorizacao=presente,
            entrada_em=timezone.make_aware(datetime.combine(hoje, time(10, 0)), agora.tzinfo),
            defaults={"entrada_por": usuarios["funcionario"]},
        )
