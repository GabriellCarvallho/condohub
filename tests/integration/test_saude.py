from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase


class SaudeIntegrationTests(TestCase):
    def test_saude_returns_200_when_database_is_available(self):
        response = self.client.get("/saude/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "banco": "ok"})

    def test_saude_returns_503_when_database_is_unavailable(self):
        with patch("condohub.saude.connection.cursor", side_effect=DatabaseError):
            response = self.client.get("/saude/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error", "banco": "indisponivel"})

    def test_saude_rejects_non_get_requests(self):
        response = self.client.post("/saude/")

        self.assertEqual(response.status_code, 405)
