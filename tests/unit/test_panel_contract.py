from django.test import SimpleTestCase

from core.painel import menu_para, provedores, registrar_menu, registrar_provedor


class PanelContractUnitTests(SimpleTestCase):
    def test_panel_registration_functions_are_explicitly_pending_1g(self):
        with self.assertRaises(NotImplementedError):
            registrar_provedor("teste", object())
        with self.assertRaises(NotImplementedError):
            registrar_menu(object())
        with self.assertRaises(NotImplementedError):
            provedores()
        with self.assertRaises(NotImplementedError):
            menu_para(object())
