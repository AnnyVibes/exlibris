"""Servidor MCP (Model Context Protocol) de Ex Libris.

Expone las herramientas de la biblioteca a cualquier cliente MCP: los agentes de n8n
(nodo «MCP Client Tool»), Claude Desktop, Claude Code, etc.

Transporte «Streamable HTTP» sin estado (especificación MCP 2025-06-18):
  POST /mcp/   cuerpo JSON-RPC 2.0 (un mensaje o una lista) → respuesta application/json
  GET  /mcp/   405: este servidor no abre un flujo SSE (está permitido por la especificación)

Autenticación: el mismo token firmado que usa la API del agente, en
«Authorization: Bearer <token>», en la cabecera «X-ExLibris-Token» o en «?token=».
El token identifica a la persona: cada agente solo ve la biblioteca de quien pregunta.
"""

import json
import logging
from urllib.parse import urlparse

from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpResponse, JsonResponse
from django.http.request import validate_host
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

from .api_ia import usuario_del_token
from .services import herramientas as h

logger = logging.getLogger(__name__)

VERSIONES = ("2025-06-18", "2025-03-26", "2024-11-05")
SERVIDOR = {"name": "exlibris", "title": "Ex Libris · Biblioteca personal", "version": "1.0.0"}
INSTRUCCIONES = (
    "Herramientas de la biblioteca personal de UNA persona en Ex Libris. En la app los préstamos se "
    "llaman «compartidos». Los id de los libros son internos: úsalos con ver_libro pero no los muestres."
)

_TEXTO = {"type": "string"}
HERRAMIENTAS = [
    {
        "name": "buscar_libros",
        "title": "Buscar libros",
        "description": "Busca libros de la biblioteca. Devuelve título, autor, género, estado (Por leer, Leyendo, Leído), "
                       "progreso, calificación, número de anotaciones y con quién está compartido. Sin filtros devuelve todos.",
        "inputSchema": {"type": "object", "properties": {
            "q": {**_TEXTO, "description": "texto a buscar en título, autor o ISBN"},
            "estado": {"type": "string", "enum": ["por_leer", "leyendo", "leido"], "description": "estado de lectura"},
            "genero": {**_TEXTO, "description": "género exacto, p. ej. Novela"},
        }},
        "annotations": {"readOnlyHint": True},
        "funcion": lambda u, a: h.buscar_libros(u, a.get("q", ""), a.get("estado", ""), a.get("genero", "")),
    },
    {
        "name": "ver_libro",
        "title": "Ver un libro",
        "description": "Detalle de un libro por su id (de buscar_libros): descripción, reseña, anotaciones, "
                       "resumen de notas e historial de compartidos.",
        "inputSchema": {"type": "object", "properties": {"id": {"type": "integer", "description": "id del libro"}},
                        "required": ["id"]},
        "annotations": {"readOnlyHint": True},
        "funcion": lambda u, a: h.ver_libro(u, int(a["id"])),
    },
    {
        "name": "libros_compartidos",
        "title": "Libros compartidos",
        "description": "Libros compartidos (prestados) ahora: con quién, contacto, desde cuándo, cuántos días y si la "
                       "devolución está vencida. Con todos=true incluye el historial de los ya devueltos.",
        "inputSchema": {"type": "object", "properties": {"todos": {"type": "boolean", "description": "incluir los devueltos"}}},
        "annotations": {"readOnlyHint": True},
        "funcion": lambda u, a: h.libros_compartidos(u, bool(a.get("todos"))),
    },
    {
        "name": "buscar_anotaciones",
        "title": "Buscar anotaciones",
        "description": "Busca en las anotaciones que la persona escribió mientras leía. Devuelve el libro, la página y el texto.",
        "inputSchema": {"type": "object", "properties": {"q": {**_TEXTO, "description": "palabra o tema a buscar"}}},
        "annotations": {"readOnlyHint": True},
        "funcion": lambda u, a: h.buscar_anotaciones(u, a.get("q", "")),
    },
    {
        "name": "resumen_biblioteca",
        "title": "Resumen de la biblioteca",
        "description": "Totales: libros, leídos, leyendo, anotaciones, compartidos, páginas leídas, calificación media "
                       "y cantidad de libros por género.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True},
        "funcion": lambda u, a: h.resumen_biblioteca(u),
    },
    {
        "name": "agregar_libro",
        "title": "Agregar un libro",
        "description": "AGREGA un libro a la biblioteca (estado «Por leer»). Úsala solo si la persona pide agregar o "
                       "registrar un libro. Necesita el título; autor e ISBN son opcionales: la app busca el ISBN, la "
                       "portada y los datos en los catálogos. No duplica: si ya existía lo indica.",
        "inputSchema": {"type": "object", "properties": {
            "titulo": {**_TEXTO, "description": "título del libro"},
            "autores": {**_TEXTO, "description": "autor o autores"},
            "isbn": {**_TEXTO, "description": "ISBN si la persona lo dio"},
        }, "required": ["titulo"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True},
        "funcion": lambda u, a: h.agregar_libro(u, a.get("titulo", ""), a.get("autores", ""), a.get("isbn", "")),
    },
]
POR_NOMBRE = {t["name"]: t for t in HERRAMIENTAS}


def _publica(t):
    return {k: v for k, v in t.items() if k != "funcion"}


def _error(id_, codigo, mensaje):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": codigo, "message": mensaje}}


def _resultado(id_, resultado):
    return {"jsonrpc": "2.0", "id": id_, "result": resultado}


def _llamar_herramienta(usuario, params):
    nombre = params.get("name")
    args = params.get("arguments") or {}
    herramienta = POR_NOMBRE.get(nombre)
    if herramienta is None:
        return None
    if not isinstance(args, dict):
        args = {}
    try:
        datos = herramienta["funcion"](usuario, args)
    except (h.NoEncontrado, ValueError, KeyError, TypeError) as exc:
        mensaje = str(exc) if not isinstance(exc, KeyError) else f"Falta el parámetro {exc}."
        return {"content": [{"type": "text", "text": mensaje}], "isError": True}
    texto = json.dumps(datos, cls=DjangoJSONEncoder, ensure_ascii=False)
    return {"content": [{"type": "text", "text": texto}], "structuredContent": json.loads(texto), "isError": False}


def atender(usuario, mensaje):
    """Procesa un mensaje JSON-RPC. Devuelve la respuesta (dict) o None si era una notificación."""
    if not isinstance(mensaje, dict) or mensaje.get("jsonrpc") != "2.0" or "method" not in mensaje:
        return _error(mensaje.get("id") if isinstance(mensaje, dict) else None, -32600, "Petición JSON-RPC inválida.")
    metodo, id_ = mensaje["method"], mensaje.get("id")
    params = mensaje.get("params") or {}
    if "id" not in mensaje:  # notificación (p. ej. notifications/initialized): no lleva respuesta
        return None
    if metodo == "initialize":
        pedida = params.get("protocolVersion")
        return _resultado(id_, {
            "protocolVersion": pedida if pedida in VERSIONES else VERSIONES[0],
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVIDOR,
            "instructions": INSTRUCCIONES,
        })
    if metodo == "ping":
        return _resultado(id_, {})
    if metodo == "tools/list":
        return _resultado(id_, {"tools": [_publica(t) for t in HERRAMIENTAS]})
    if metodo == "tools/call":
        resultado = _llamar_herramienta(usuario, params)
        if resultado is None:
            return _error(id_, -32602, f"Herramienta desconocida: {params.get('name')}")
        return _resultado(id_, resultado)
    return _error(id_, -32601, f"Método no disponible: {metodo}")


def _origen_permitido(request):
    """Contra «DNS rebinding»: si el navegador manda Origin, debe ser un host permitido."""
    origen = request.headers.get("Origin")
    if not origen:
        return True
    host = urlparse(origen).hostname or ""
    return validate_host(host, settings.ALLOWED_HOSTS)


@csrf_exempt  # autenticación por token firmado, no por cookie de sesión
def servidor(request):
    if request.method != "POST":
        respuesta = HttpResponse(status=405)
        respuesta["Allow"] = "POST"
        return respuesta
    if not _origen_permitido(request):
        return JsonResponse(_error(None, -32000, "Origen no permitido."), status=403)
    auth = request.headers.get("Authorization", "")
    token = (auth[7:].strip() if auth.lower().startswith("bearer ") else "") \
        or request.headers.get("X-ExLibris-Token") or request.GET.get("token", "")
    usuario = usuario_del_token(token)
    if usuario is None:
        respuesta = JsonResponse(_error(None, -32001, "Token inválido o caducado."), status=401)
        respuesta["WWW-Authenticate"] = 'Bearer realm="exlibris"'
        return respuesta
    try:
        cuerpo = json.loads(request.body or b"")
    except ValueError:
        return JsonResponse(_error(None, -32700, "El cuerpo no es JSON."), status=400)

    if isinstance(cuerpo, list):
        respuestas = [r for r in (atender(usuario, m) for m in cuerpo) if r is not None]
    else:
        respuestas = atender(usuario, cuerpo)
    if not respuestas:  # solo notificaciones
        return HttpResponse(status=202)
    if isinstance(cuerpo, dict) and cuerpo.get("method") == "tools/call":
        logger.info("MCP %s → %s", usuario.username, (cuerpo.get("params") or {}).get("name"))
    return JsonResponse(respuestas, safe=False, json_dumps_params={"ensure_ascii": False})
