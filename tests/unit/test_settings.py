import os
from unittest.mock import patch

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from condohub.settings import _env_bool, _env_list, _secret_key
from dashboard.context_processors import menu


class SettingsUnitTests(SimpleTestCase):
    def test_env_bool_accepts_true_and_false_values(self):
        with patch.dict(os.environ, {"TEST_BOOL": "yes"}):
            self.assertTrue(_env_bool("TEST_BOOL", False))
        with patch.dict(os.environ, {"TEST_BOOL": "0"}):
            self.assertFalse(_env_bool("TEST_BOOL", True))

    def test_env_bool_rejects_invalid_value(self):
        with patch.dict(os.environ, {"TEST_BOOL": "maybe"}):
            with self.assertRaises(ImproperlyConfigured):
                _env_bool("TEST_BOOL", False)

    def test_env_list_splits_and_trims_hosts(self):
        with patch.dict(os.environ, {"TEST_HOSTS": "localhost, 127.0.0.1,, example.test "}):
            self.assertEqual(
                _env_list("TEST_HOSTS", []), ["localhost", "127.0.0.1", "example.test"]
            )

    def test_secret_is_required_when_debug_is_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ImproperlyConfigured):
                _secret_key(False)

    def test_secret_uses_environment_value(self):
        with patch.dict(os.environ, {"DJANGO_SECRET_KEY": "from-env"}):
            self.assertEqual(_secret_key(False), "from-env")

    def test_template_menu_context_processor_is_preserved(self):
        processors = settings.TEMPLATES[0]["OPTIONS"]["context_processors"]
        self.assertIn("dashboard.context_processors.menu", processors)

    def test_menu_context_processor_handles_anonymous_user(self):
        request = type("Request", (), {"user": type("User", (), {"is_authenticated": False})()})()

        self.assertEqual(menu(request), {"menu": []})

    def test_menu_context_processor_handles_unimplemented_panel(self):
        request = type("Request", (), {"user": type("User", (), {"is_authenticated": True})()})()

        self.assertEqual(menu(request), {"menu": []})
