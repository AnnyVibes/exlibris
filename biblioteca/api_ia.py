"""API JSON de solo lectura para las herramientas del agente de IA (n8n).

Cada petición debe traer el token firmado que Django envía al agente en cada pregunta
(cabecera «X-ExLibris-Token» o parámetro «token»). El token identifica a la persona y caduca,
así el agente solo puede ver la biblioteca de quien pregunta.
"""

from functools import wraps

from django.contrib.auth import get_user_model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .services import herramientas as h
from .services.ia import usuario_de_token


def usuario_del_token(token):
    uid = usuario_de_token(token) if token else None
    return get_user_model().objects.filter(pk=uid, is_active=True).first() if uid else None


def con_token(vista, metodo="GET"):
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        token = request.headers.get("X-ExLibris-Token") or request.GET.get("token", "")
        usuario = usuario_del_token(token)
        if usuario is None:
            return JsonResponse({"error": "Token inválido o caducado."}, status=401)
        request.usuario_ia = usuario
        return vista(request, *args, **kwargs)
    if metodo == "POST":
        # Autenticación por token firmado (no por cookie de sesión): no aplica CSRF.
        return csrf_exempt(require_POST(envoltura))
    return require_GET(envoltura)


def _json(datos, status=200):
    return JsonResponse(datos, status=status, json_dumps_params={"ensure_ascii": False})


@con_token
def libros(request):
    """Busca libros. Filtros: q (título, autor, ISBN), estado (por_leer, leyendo, leido), genero."""
    g = request.GET
    return _json(h.buscar_libros(request.usuario_ia, g.get("q", ""), g.get("estado", ""), g.get("genero", "")))


@con_token
def libro(request, pk):
    try:
        return _json(h.ver_libro(request.usuario_ia, pk))
    except h.NoEncontrado as exc:
        return _json({"error": str(exc)}, status=404)


@con_token
def compartidos(request):
    """Libros compartidos ahora (y el historial si «todos=1»)."""
    return _json(h.libros_compartidos(request.usuario_ia, request.GET.get("todos") == "1"))


@con_token
def anotaciones(request):
    """Busca en las anotaciones por texto (q)."""
    return _json(h.buscar_anotaciones(request.usuario_ia, request.GET.get("q", "")))


@con_token
def resumen(request):
    """Totales de la biblioteca y géneros."""
    return _json(h.resumen_biblioteca(request.usuario_ia))


def agregar_libro(request):
    """Única acción de escritura del agente: agrega un libro (título, autores e ISBN opcional)."""
    import json
    try:
        datos = json.loads(request.body or b"{}")
    except ValueError:
        datos = None
    if not isinstance(datos, dict):
        datos = request.POST.dict()
    try:
        resultado = h.agregar_libro(request.usuario_ia, datos.get("titulo", ""), datos.get("autores", ""), datos.get("isbn", ""))
    except ValueError as exc:
        return _json({"error": str(exc)}, status=400)
    return _json(resultado, status=201 if resultado["creado"] else 200)


agregar_libro = con_token(agregar_libro, metodo="POST")
