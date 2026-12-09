"""Testes de integração das telas de reserva — parte 3G (HU05)."""

from datetime import time, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from contas.models import Papel
from core.testes.contratos import ContratoAcesso
from core.testes.fabricas import criar_usuario
from core.testes.matriz_acesso import MATRIZ
from reservas.models import AreaComum, Reserva


def h(texto: str) -> time:
    return time.fromisoformat(texto)


class TesteAcessoNova(ContratoAcesso, TestCase):
    url_name = "reservas:nova"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoMinhas(ContratoAcesso, TestCase):
    url_name = "reservas:minhas"
    papeis_permitidos = MATRIZ[url_name]


class TesteAcessoTodas(ContratoAcesso, TestCase):
    url_name = "reservas:todas"
    papeis_permitidos = MATRIZ[url_name]


class Base(TestCase):
    def setUp(self):
        self.sindico = criar_usuario(Papel.SINDICO)
        self.morador = criar_usuario(Papel.MORADOR)
        self.salao = AreaComum.objects.create(nome="Salão de festas")
        self.dia = timezone.localdate() + timedelta(days=5)

    def dados(self, inicio, fim, **mudancas):
        return {
            "area": self.salao.pk,
            "data": self.dia.isoformat(),
            "inicio": inicio,
            "fim": fim,
            **mudancas,
        }

    def reserva_existente(self, inicio, fim, **campos):
        campos.setdefault("morador", criar_usuario(Papel.MORADOR))
        return Reserva.objects.create(
            area=self.salao, data=self.dia, inicio=h(inicio), fim=h(fim), **campos
        )


class TesteAutorizacaoConfereBanco(Base):
    """Só morador reserva — confere a resposta E o banco."""

    def test_sindico_e_funcionario_recebem_403_e_nada_e_gravado(self):
        for papel in (Papel.SINDICO, Papel.FUNCIONARIO):
            with self.subTest(papel=papel):
                self.client.force_login(criar_usuario(papel))
                resposta = self.client.post(reverse("reservas:nova"), self.dados("10:00", "12:00"))
                self.assertEqual(resposta.status_code, 403)
                self.assertFalse(Reserva.objects.exists())


class TesteNovaReserva(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.morador)

    def test_caminho_que_funciona_confirma_e_vai_para_minhas_reservas(self):
        resposta = self.client.post(
            reverse("reservas:nova"), self.dados("10:00", "12:00"), follow=True
        )
        self.assertRedirects(resposta, reverse("reservas:minhas"))
        self.assertContains(resposta, "Reserva confirmada")
        self.assertEqual(Reserva.objects.get().morador, self.morador)

    def test_recusa_sobreposicao_mostrando_o_horario_ocupado(self):
        self.reserva_existente("10:00", "12:00")
        resposta = self.client.post(reverse("reservas:nova"), self.dados("11:00", "13:00"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Horário indisponível nesta área.")
        self.assertContains(resposta, "10:00–12:00")
        self.assertEqual(Reserva.objects.count(), 1)

    def test_recusa_termino_antes_do_inicio(self):
        resposta = self.client.post(reverse("reservas:nova"), self.dados("12:00", "10:00"))
        self.assertContains(resposta, "O término deve ser depois do início.")
        self.assertFalse(Reserva.objects.exists())

    def test_area_desativada_nao_aceita_reserva(self):
        self.salao.ativa = False
        self.salao.save()
        resposta = self.client.post(reverse("reservas:nova"), self.dados("10:00", "12:00"))
        self.assertContains(resposta, "Área indisponível.")
        self.assertFalse(Reserva.objects.exists())

    def test_area_e_data_na_url_mostram_horarios_ocupados(self):
        self.reserva_existente("08:00", "09:00")
        url = reverse("reservas:nova")
        resposta = self.client.get(url, {"area": self.salao.pk, "data": self.dia.isoformat()})
        self.assertContains(resposta, "08:00–09:00")
        outro_dia = (self.dia + timedelta(days=1)).isoformat()
        resposta = self.client.get(url, {"area": self.salao.pk, "data": outro_dia})
        self.assertContains(resposta, "O dia está livre")

    def test_area_e_data_na_url_preservam_a_data_do_campo(self):
        resposta = self.client.get(
            reverse("reservas:nova"), {"area": self.salao.pk, "data": self.dia.isoformat()}
        )
        self.assertContains(resposta, f'value="{self.dia.isoformat()}"')

    def test_parametros_invalidos_na_url_nao_quebram(self):
        for consulta in (
            {"area": "x", "data": "y"},
            {"area": 9999, "data": "2030-01-01"},
            {"data": "2030-13-40"},
        ):
            with self.subTest(consulta=consulta):
                resposta = self.client.get(reverse("reservas:nova"), consulta)
                self.assertEqual(resposta.status_code, 200)
                self.assertNotContains(resposta, "Horários já reservados")


class TesteListasDeReservas(Base):
    def test_minhas_reservas_nao_mostra_as_dos_outros(self):
        self.reserva_existente("15:00", "16:00")
        self.client.force_login(self.morador)
        resposta = self.client.get(reverse("reservas:minhas"))
        self.assertNotContains(resposta, "15:00")
        self.assertContains(resposta, "Você ainda não tem reservas.")
        self.reserva_existente("10:00", "11:00", morador=self.morador)
        resposta = self.client.get(reverse("reservas:minhas"))
        self.assertContains(resposta, "10:00–11:00")
        self.assertContains(resposta, "Confirmada")

    def test_sindico_ve_todas_e_filtra(self):
        quadra = AreaComum.objects.create(nome="Quadra")
        self.reserva_existente("10:00", "11:00")
        Reserva.objects.create(
            area=quadra, morador=self.morador, data=self.dia, inicio=h("15:00"), fim=h("16:00")
        )
        self.client.force_login(self.sindico)
        url = reverse("reservas:todas")
        resposta = self.client.get(url)
        self.assertContains(resposta, "10:00–11:00")
        self.assertContains(resposta, "15:00–16:00")
        self.assertNotContains(self.client.get(url, {"area": quadra.pk}), "10:00–11:00")
        outro_dia = (self.dia + timedelta(days=1)).isoformat()
        self.assertContains(self.client.get(url, {"data": outro_dia}), "Nenhuma reserva")

    def test_morador_ve_atalhos_de_reserva_na_lista_de_areas(self):
        self.client.force_login(self.morador)
        resposta = self.client.get(reverse("reservas:areas"))
        self.assertContains(resposta, "Fazer reserva")
        self.assertContains(resposta, f"?area={self.salao.pk}")
