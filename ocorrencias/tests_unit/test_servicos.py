from django.test import TestCase

from contas.models import Papel
from core.excecoes import DadosInvalidos, NaoEncontrado, PermissaoNegada
from core.testes.fabricas import criar_usuario
from ocorrencias.excecoes import TransicaoInvalida
from ocorrencias.models import EstadoOcorrencia, Ocorrencia
from ocorrencias.servicos import (
    alterar_estado,
    listar_ocorrencias,
    obter_ocorrencia,
    registrar_ocorrencia,
)


class OcorrenciasServiceUnitTests(TestCase):
    def setUp(self):
        self.morador = criar_usuario(Papel.MORADOR)
        self.outro_morador = criar_usuario(Papel.MORADOR)
        self.sindico = criar_usuario(Papel.SINDICO)
        self.funcionario = criar_usuario(Papel.FUNCIONARIO)

    def test_registrar_define_autor_e_estado_aberta(self):
        ocorrencia = registrar_ocorrencia(self.morador, "Portão", "O portão está travando.")

        self.assertEqual(ocorrencia.autor, self.morador)
        self.assertEqual(ocorrencia.estado, EstadoOcorrencia.ABERTA)

    def test_registrar_recusa_titulo_ou_descricao_vazios(self):
        for titulo, descricao, campo in (("", "descrição", "titulo"), ("título", "", "descricao")):
            with self.subTest(campo=campo):
                with self.assertRaises(DadosInvalidos) as contexto:
                    registrar_ocorrencia(self.morador, titulo, descricao)
                self.assertIn(campo, contexto.exception.erros)
        self.assertEqual(Ocorrencia.objects.count(), 0)

    def test_registrar_exige_morador(self):
        for usuario in (self.sindico, self.funcionario):
            with self.subTest(papel=usuario.papel):
                with self.assertRaises(PermissaoNegada):
                    registrar_ocorrencia(usuario, "Título", "Descrição")

    def test_listar_isola_morador_e_filtra_estado_valido(self):
        propria = registrar_ocorrencia(self.morador, "Própria", "Descrição")
        registrar_ocorrencia(self.outro_morador, "Outra", "Descrição")
        propria.estado = EstadoOcorrencia.RESOLVIDA
        propria.save(update_fields=["estado"])

        self.assertEqual(list(listar_ocorrencias(self.morador)), [propria])
        self.assertEqual(
            list(listar_ocorrencias(self.sindico)),
            list(Ocorrencia.objects.order_by("-aberta_em", "-id")),
        )
        self.assertEqual(list(listar_ocorrencias(self.morador, "XYZ")), [propria])
        self.assertEqual(
            list(listar_ocorrencias(self.sindico, EstadoOcorrencia.RESOLVIDA)), [propria]
        )

    def test_obter_esconde_ocorrencia_de_outro_morador(self):
        outra = registrar_ocorrencia(self.outro_morador, "Privada", "Descrição")

        with self.assertRaises(NaoEncontrado):
            obter_ocorrencia(self.morador, outra.pk)
        self.assertEqual(obter_ocorrencia(self.sindico, outra.pk), outra)

    def test_alterar_estado_respeita_transicoes(self):
        ocorrencia = registrar_ocorrencia(self.morador, "Estado", "Descrição")

        ocorrencia = alterar_estado(
            self.sindico,
            ocorrencia.pk,
            EstadoOcorrencia.EM_ANDAMENTO,
            EstadoOcorrencia.ABERTA,
        )
        ocorrencia = alterar_estado(
            self.sindico,
            ocorrencia.pk,
            EstadoOcorrencia.RESOLVIDA,
            EstadoOcorrencia.EM_ANDAMENTO,
        )
        self.assertEqual(ocorrencia.estado, EstadoOcorrencia.RESOLVIDA)

        with self.assertRaises(TransicaoInvalida):
            alterar_estado(
                self.sindico,
                ocorrencia.pk,
                EstadoOcorrencia.ABERTA,
                EstadoOcorrencia.RESOLVIDA,
            )

    def test_alterar_estado_exige_sindico_e_registro_existente(self):
        for usuario in (self.morador, self.funcionario):
            with self.subTest(papel=usuario.papel):
                with self.assertRaises(PermissaoNegada):
                    alterar_estado(
                        usuario, 9999, EstadoOcorrencia.RESOLVIDA, EstadoOcorrencia.ABERTA
                    )
        with self.assertRaises(NaoEncontrado):
            alterar_estado(
                self.sindico,
                9999,
                EstadoOcorrencia.RESOLVIDA,
                EstadoOcorrencia.ABERTA,
            )

    def test_alterar_estado_recusa_estado_invalido(self):
        ocorrencia = registrar_ocorrencia(self.morador, "Estado", "Descrição")

        with self.assertRaises(TransicaoInvalida):
            alterar_estado(self.sindico, ocorrencia.pk, "INVALIDO", EstadoOcorrencia.ABERTA)
        with self.assertRaises(TransicaoInvalida):
            alterar_estado(self.sindico, ocorrencia.pk, EstadoOcorrencia.RESOLVIDA, "INVALIDO")
