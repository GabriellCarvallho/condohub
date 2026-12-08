"""Testes unitários da reserva de áreas comuns — parte 3G (HU05, RAD §4.3)."""

from datetime import date, datetime, time, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.utils import timezone

from contas.models import Papel
from core.excecoes import NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario
from reservas import servicos
from reservas.excecoes import AreaIndisponivel, ConflitoDeHorario, IntervaloInvalido
from reservas.models import AreaComum, Reserva

RECIFE = ZoneInfo("America/Recife")
AGORA = datetime(2027, 3, 1, 9, 0, tzinfo=RECIFE)  # relógio falso: 01/03/2027 09:00
HOJE = AGORA.date()
AMANHA = HOJE + timedelta(days=1)


def h(texto: str) -> time:
    return time.fromisoformat(texto)


class Base(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.morador = criar_usuario(Papel.MORADOR)
        self.salao = AreaComum.objects.create(nome="Salão de festas")

    def reservar(self, inicio, fim, data=AMANHA, area=None, morador=None):
        return servicos.reservar(
            morador or self.morador, (area or self.salao).pk, data, h(inicio), h(fim), agora=AGORA
        )


class TesteReservar(Base):
    def test_caminho_que_funciona_confirma_quando_livre(self):
        reserva = self.reservar("10:00", "12:00")
        self.assertEqual(reserva.morador, self.morador)
        self.assertEqual(Reserva.objects.count(), 1)

    def test_recusa_termino_igual_ou_antes_do_inicio(self):
        for inicio, fim in (("10:00", "10:00"), ("12:00", "10:00")):
            with self.subTest(inicio=inicio, fim=fim), self.assertRaises(IntervaloInvalido) as ctx:
                self.reservar(inicio, fim)
            self.assertIn("fim", ctx.exception.erros)
        self.assertFalse(Reserva.objects.exists())

    def test_recusa_as_cinco_formas_de_sobreposicao(self):
        self.reservar("10:00", "12:00")
        casos = [
            ("11:00", "13:00"),  # começa dentro
            ("09:00", "10:30"),  # termina dentro
            ("10:00", "12:00"),  # igual
            ("09:00", "13:00"),  # cobre tudo
            ("10:30", "11:30"),  # fica dentro
        ]
        for inicio, fim in casos:
            with self.subTest(inicio=inicio, fim=fim), self.assertRaises(ConflitoDeHorario):
                self.reservar(inicio, fim, morador=criar_usuario(Papel.MORADOR))
        self.assertEqual(Reserva.objects.count(), 1)

    def test_horarios_encostados_podem(self):
        self.reservar("10:00", "12:00")
        self.reservar("12:00", "14:00")
        self.reservar("08:00", "10:00")
        self.assertEqual(Reserva.objects.count(), 3)

    def test_mesmo_horario_em_outra_area_ou_outra_data_pode(self):
        self.reservar("10:00", "12:00")
        self.reservar("10:00", "12:00", area=AreaComum.objects.create(nome="Quadra"))
        self.reservar("10:00", "12:00", data=AMANHA + timedelta(days=1))
        self.assertEqual(Reserva.objects.count(), 3)

    def test_recusa_data_ou_horario_passado(self):
        with self.assertRaises(IntervaloInvalido):
            self.reservar("10:00", "12:00", data=HOJE - timedelta(days=1))
        with self.assertRaises(IntervaloInvalido):
            self.reservar("08:00", "10:00", data=HOJE)  # 08:00 já passou às 09:00
        self.reservar("09:30", "10:00", data=HOJE)  # ainda vai acontecer hoje

    def test_recusa_area_inativa_ou_inexistente(self):
        self.salao.ativa = False
        self.salao.save()
        with self.assertRaises(AreaIndisponivel):
            self.reservar("10:00", "12:00")
        with self.assertRaises(NaoEncontrado):
            servicos.reservar(self.morador, 9999, AMANHA, h("10:00"), h("11:00"), agora=AGORA)

    def test_so_morador_reserva(self):
        for papel in (Papel.SINDICO, Papel.FUNCIONARIO):
            with self.subTest(papel=papel), self.assertRaises(PermissaoNegada):
                self.reservar("10:00", "11:00", morador=criar_usuario(papel))
        self.assertFalse(Reserva.objects.exists())

    def test_sem_relogio_falso_usa_a_hora_atual(self):
        futuro = timezone.localdate() + timedelta(days=30)
        servicos.reservar(self.morador, self.salao.pk, futuro, h("10:00"), h("11:00"))
        self.assertEqual(Reserva.objects.count(), 1)

    def test_relogio_global_tambem_e_respeitado(self):
        with mock.patch("reservas.servicos.timezone.localtime", return_value=AGORA):
            servicos.reservar(self.morador, self.salao.pk, AMANHA, h("10:00"), h("11:00"))
        self.assertEqual(Reserva.objects.count(), 1)

    def test_fuso_de_recife(self):
        # 02:30 UTC de 02/03 = 23:30 de 01/03 em Recife (UTC-3).
        agora_utc = datetime(2027, 3, 2, 2, 30, tzinfo=ZoneInfo("UTC"))
        dia = date(2027, 3, 1)
        with self.assertRaises(IntervaloInvalido):
            servicos.reservar(
                self.morador, self.salao.pk, dia, h("23:00"), h("23:15"), agora=agora_utc
            )
        servicos.reservar(self.morador, self.salao.pk, dia, h("23:45"), h("23:59"), agora=agora_utc)

    def test_desativar_area_mantem_reservas(self):
        self.reservar("10:00", "12:00")
        servicos.atualizar_area(self.sindico, self.salao.pk, ativa=False)
        self.assertEqual(Reserva.objects.count(), 1)


class TesteConsultas(Base):
    def test_horarios_ocupados_ordenados_e_sem_nome(self):
        self.reservar("14:00", "15:00")
        self.reservar("08:00", "09:00")
        ocupados = servicos.horarios_ocupados(criar_usuario(Papel.MORADOR), self.salao.pk, AMANHA)
        self.assertEqual(ocupados, [(h("08:00"), h("09:00")), (h("14:00"), h("15:00"))])

    def test_morador_ve_so_as_suas_e_sindico_ve_todas(self):
        outro = criar_usuario(Papel.MORADOR)
        minha = self.reservar("10:00", "11:00")
        dele = self.reservar("11:00", "12:00", morador=outro)
        self.assertEqual(list(servicos.listar_reservas(self.morador)), [minha])
        self.assertEqual(list(servicos.listar_reservas(self.sindico)), [minha, dele])

    def test_filtros_do_sindico(self):
        quadra = AreaComum.objects.create(nome="Quadra")
        r1 = self.reservar("10:00", "11:00")
        r2 = self.reservar("10:00", "11:00", area=quadra, data=AMANHA + timedelta(days=1))
        self.assertEqual(list(servicos.listar_reservas(self.sindico, area_id=quadra.pk)), [r2])
        self.assertEqual(list(servicos.listar_reservas(self.sindico, data=AMANHA)), [r1])

    def test_funcionario_nao_lista(self):
        with self.assertRaises(PermissaoNegada):
            servicos.listar_reservas(criar_usuario(Papel.FUNCIONARIO))

    def test_proximas_reservas(self):
        hoje = timezone.localdate()
        futura = Reserva.objects.create(
            area=self.salao,
            morador=self.morador,
            data=hoje + timedelta(days=2),
            inicio=h("10:00"),
            fim=h("11:00"),
        )
        Reserva.objects.create(
            area=self.salao,
            morador=self.morador,
            data=hoje - timedelta(days=2),
            inicio=h("10:00"),
            fim=h("11:00"),
        )
        self.assertEqual(list(servicos.proximas_reservas(self.morador)), [futura])
        with self.assertRaises(PermissaoNegada):
            servicos.proximas_reservas(self.sindico)
