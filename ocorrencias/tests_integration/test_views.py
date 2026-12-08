from django.test import TestCase
from django.urls import reverse

from contas.models import Papel
from core.testes.fabricas import criar_usuario
from ocorrencias.models import EstadoOcorrencia, Ocorrencia
from ocorrencias.servicos import registrar_ocorrencia


class OcorrenciasViewIntegrationTests(TestCase):
    def setUp(self):
        self.morador = criar_usuario(Papel.MORADOR)
        self.outro_morador = criar_usuario(Papel.MORADOR)
        self.sindico = criar_usuario(Papel.SINDICO)
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)

    def test_morador_posts_occurrence_and_forged_author_is_ignored(self):
        self.client.force_login(self.morador)
        response = self.client.post(
            reverse("ocorrencias:nova"),
            {
                "titulo": "Barulho",
                "descricao": "Há barulho à noite.",
                "autor": self.outro_morador.pk,
            },
        )

        self.assertRedirects(response, reverse("ocorrencias:lista"))
        ocorrencia = Ocorrencia.objects.get()
        self.assertEqual(ocorrencia.autor, self.morador)
        self.assertEqual(ocorrencia.estado, EstadoOcorrencia.ABERTA)

    def test_invalid_occurrence_post_does_not_create_record(self):
        self.client.force_login(self.morador)
        response = self.client.post(reverse("ocorrencias:nova"), {"titulo": "", "descricao": ""})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "obrigatório")
        self.assertEqual(Ocorrencia.objects.count(), 0)

    def test_wrong_roles_receive_403_when_registering(self):
        for usuario in (self.sindico, self.funcionario):
            with self.subTest(papel=usuario.papel):
                self.client.force_login(usuario)
                response = self.client.post(
                    reverse("ocorrencias:nova"), {"titulo": "x", "descricao": "y"}
                )
                self.assertEqual(response.status_code, 403)

    def test_morador_lists_only_own_and_other_detail_is_404(self):
        propria = registrar_ocorrencia(self.morador, "Própria", "Descrição")
        outra = registrar_ocorrencia(self.outro_morador, "Outra", "Descrição")
        self.client.force_login(self.morador)

        response = self.client.get(reverse("ocorrencias:lista"))
        self.assertContains(response, propria.titulo)
        self.assertNotContains(response, outra.titulo)
        self.assertEqual(
            self.client.get(reverse("ocorrencias:detalhe", args=[outra.pk])).status_code,
            404,
        )

    def test_sindico_sees_all_and_changes_state_through_detail(self):
        ocorrencia = registrar_ocorrencia(self.morador, "Problema", "Descrição")
        self.client.force_login(self.sindico)
        self.assertContains(self.client.get(reverse("ocorrencias:lista")), ocorrencia.titulo)

        response = self.client.post(
            reverse("ocorrencias:detalhe", args=[ocorrencia.pk]),
            {
                "estado_esperado": EstadoOcorrencia.ABERTA,
                "novo_estado": EstadoOcorrencia.EM_ANDAMENTO,
            },
        )
        self.assertRedirects(response, reverse("ocorrencias:detalhe", args=[ocorrencia.pk]))
        ocorrencia.refresh_from_db()
        self.assertEqual(ocorrencia.estado, EstadoOcorrencia.EM_ANDAMENTO)

    def test_morador_and_funcionario_cannot_change_state(self):
        ocorrencia = registrar_ocorrencia(self.morador, "Problema", "Descrição")
        payload = {
            "estado_esperado": EstadoOcorrencia.ABERTA,
            "novo_estado": EstadoOcorrencia.RESOLVIDA,
        }
        for usuario in (self.morador, self.funcionario):
            with self.subTest(papel=usuario.papel):
                self.client.force_login(usuario)
                self.assertEqual(
                    self.client.post(
                        reverse("ocorrencias:detalhe", args=[ocorrencia.pk]), payload
                    ).status_code,
                    403,
                )
