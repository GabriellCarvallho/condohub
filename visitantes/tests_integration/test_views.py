from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from visitantes.models import AutorizacaoVisita, RegistroAcesso
from visitantes.tests_unit.apoio import criar_apartamento


class VisitantesViewsTests(TestCase):
    def setUp(self):
        self.morador = criar_usuario(Papel.MORADOR)
        self.outro_morador = criar_usuario(Papel.MORADOR)
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.sindico = criar_usuario(Papel.SINDICO)
        self.apartamento = criar_apartamento("A", "101", morador=self.morador)
        self.outro_apartamento = criar_apartamento("B", "202")

    def test_post_ignores_forged_apartment_and_creates_server_apartment(self):
        self.client.force_login(self.morador)
        response = self.client.post(
            reverse("visitantes:autorizacao_nova"),
            {
                "nome_visitante": "Visitante",
                "data_prevista": date.today(),
                "apartamento": self.outro_apartamento.pk,
            },
        )
        self.assertRedirects(response, reverse("visitantes:autorizacoes"))
        self.assertEqual(AutorizacaoVisita.objects.get().apartamento, self.apartamento)

    def test_empty_name_and_past_date_render_form_errors(self):
        self.client.force_login(self.morador)
        response = self.client.post(
            reverse("visitantes:autorizacao_nova"),
            {"nome_visitante": "", "data_prevista": date.today() - timedelta(days=1)},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "obrigatório")
        response = self.client.post(
            reverse("visitantes:autorizacao_nova"),
            {
                "nome_visitante": "Visitante",
                "data_prevista": date.today() - timedelta(days=1),
            },
        )
        self.assertContains(response, "Data passada")
        self.assertEqual(AutorizacaoVisita.objects.count(), 0)

    def test_staff_cannot_authorize_and_invalid_entry_is_404(self):
        self.client.force_login(self.funcionario)
        self.assertEqual(
            self.client.post(
                reverse("visitantes:autorizacao_nova"),
                {"nome_visitante": "Visitante", "data_prevista": date.today()},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("visitantes:entrada", args=[99999])).status_code,
            404,
        )

    def test_authorizations_are_private_to_morador_and_staff_can_enter_and_exit(self):
        own = AutorizacaoVisita.objects.create(
            nome_visitante="Próprio",
            data_prevista=date.today(),
            apartamento=self.apartamento,
            autorizado_por=self.morador,
        )
        other_apartment = criar_apartamento("C", "303")
        other = AutorizacaoVisita.objects.create(
            nome_visitante="Outro",
            data_prevista=date.today(),
            apartamento=other_apartment,
            autorizado_por=self.outro_morador,
        )
        self.client.force_login(self.morador)
        response = self.client.get(reverse("visitantes:autorizacoes"))
        self.assertContains(response, "Próprio")
        self.assertNotContains(response, "Outro")
        self.client.force_login(self.funcionario)
        response = self.client.post(reverse("visitantes:entrada", args=[own.pk]))
        self.assertRedirects(response, reverse("visitantes:autorizacoes"))
        registro = RegistroAcesso.objects.get(autorizacao=own)
        response = self.client.post(reverse("visitantes:saida", args=[registro.pk]))
        self.assertRedirects(response, reverse("visitantes:presentes"))
        self.assertIsNotNone(RegistroAcesso.objects.get(pk=registro.pk).saida_em)
        self.assertNotEqual(own.pk, other.pk)

    def test_history_filter_and_presentes_page(self):
        autorizacao = AutorizacaoVisita.objects.create(
            nome_visitante="Histórico",
            data_prevista=date.today(),
            apartamento=self.apartamento,
            autorizado_por=self.morador,
        )
        RegistroAcesso.objects.create(autorizacao=autorizacao, entrada_por=self.funcionario)
        self.client.force_login(self.sindico)
        response = self.client.get(
            reverse("visitantes:historico"),
            {"inicio": date.today().isoformat(), "fim": date.today().isoformat()},
        )
        self.assertContains(response, "Histórico")
        self.assertEqual(self.client.get(reverse("visitantes:presentes")).status_code, 200)


class VisitantesInterfaceTests(TestCase):
    def test_portaria_no_menu_com_visitantes_presentes_para_funcionario(self):
        self.client.force_login(criar_usuario(Papel.FUNCIONARIO))
        resposta = self.client.get(reverse("dashboard:inicio"))
        self.assertContains(resposta, ">Portaria</div>", count=1)
        self.assertContains(resposta, ">Visitantes presentes</a>")

    def test_morador_nao_ve_visitantes_presentes_no_menu(self):
        self.client.force_login(criar_usuario(Papel.MORADOR))
        resposta = self.client.get(reverse("dashboard:inicio"))
        self.assertNotContains(resposta, ">Visitantes presentes</a>")

    def test_filtro_do_historico_mantem_as_datas_no_campo(self):
        self.client.force_login(criar_usuario(Papel.SINDICO))
        resposta = self.client.get(
            reverse("visitantes:historico"), {"inicio": "2026-12-01", "fim": "2026-12-09"}
        )
        self.assertContains(resposta, 'value="2026-12-01"')
        self.assertContains(resposta, 'value="2026-12-09"')


class AcoesDaPortariaTests(TestCase):
    """Só o funcionário registra entrada e saída; o síndico só consulta."""

    def setUp(self):
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)
        self.sindico = criar_usuario(Papel.SINDICO)
        morador = criar_usuario(Papel.MORADOR)
        apartamento = criar_apartamento("A", "101", morador=morador)
        autorizacao = AutorizacaoVisita.objects.create(
            apartamento=apartamento,
            nome_visitante="Visitante",
            data_prevista=date.today(),
            autorizado_por=morador,
        )
        RegistroAcesso.objects.create(autorizacao=autorizacao, entrada_por=self.funcionario)

    def test_sindico_nao_ve_links_de_entrada_e_saida(self):
        self.client.force_login(self.sindico)
        self.assertNotContains(
            self.client.get(reverse("visitantes:autorizacoes")), "Registrar entrada"
        )
        self.assertNotContains(self.client.get(reverse("visitantes:presentes")), "Registrar saída")

    def test_funcionario_ve_links_de_entrada_e_saida(self):
        self.client.force_login(self.funcionario)
        self.assertContains(
            self.client.get(reverse("visitantes:autorizacoes")), "Registrar entrada"
        )
        self.assertContains(self.client.get(reverse("visitantes:presentes")), "Registrar saída")
