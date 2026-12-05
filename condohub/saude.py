"""Endpoint de saúde da aplicação e do banco de dados."""

from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def saude(request):
    """Responde se a aplicação consegue consultar o banco."""
    del request
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "error", "banco": "indisponivel"}, status=503)
    return JsonResponse({"status": "ok", "banco": "ok"})
