from django.test import TestCase

from core.testes.contratos import ContratoAcesso
from core.testes.matriz_acesso import MATRIZ


class ManutencaoListaAccessTests(ContratoAcesso, TestCase):
    url_name = "manutencao:lista"
    papeis_permitidos = MATRIZ[url_name]


class ManutencaoNovoAccessTests(ContratoAcesso, TestCase):
    url_name = "manutencao:novo"
    papeis_permitidos = MATRIZ[url_name]
