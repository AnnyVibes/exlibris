"""Genera un token para conectar un cliente MCP (Claude Desktop, Claude Code, MCP Inspector…) a Ex Libris.

  python manage.py token_mcp demo              token de 8 horas para la cuenta «demo»
  python manage.py token_mcp demo --horas 24
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from biblioteca.services.ia import MAX_MINUTOS_TOKEN, token_para


class Command(BaseCommand):
    help = "Muestra un token firmado para usar el servidor MCP de Ex Libris (/mcp/) con la cuenta indicada."

    def add_arguments(self, parser):
        parser.add_argument("usuario")
        parser.add_argument("--horas", type=int, default=8, help="Duración del token (máximo 168 = 7 días).")

    def handle(self, *args, **op):
        usuario = get_user_model().objects.filter(username=op["usuario"]).first()
        if usuario is None:
            raise CommandError(f"No existe la cuenta «{op['usuario']}».")
        minutos = min(max(op["horas"], 1) * 60, MAX_MINUTOS_TOKEN)
        token = token_para(usuario, minutos)
        url = f"{settings.EXLIBRIS_API_URL}/mcp/"
        self.stdout.write(self.style.SUCCESS(f"Token MCP para «{usuario.username}» (válido {minutos // 60} h):"))
        self.stdout.write(token)
        self.stdout.write("")
        self.stdout.write(f"Servidor MCP: {url}")
        self.stdout.write(f'Claude Code:  claude mcp add --transport http exlibris {url} --header "Authorization: Bearer {token}"')
