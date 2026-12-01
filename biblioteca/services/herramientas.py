"""Herramientas de los agentes de IA: consultas sobre la biblioteca de UNA persona.

Las usan dos puertas de entrada con la misma lógica:
- la API JSON /api/ia/ (herramientas HTTP), y
- el servidor MCP /mcp/ (Model Context Protocol), que es como las usan los agentes de n8n.

Cada función recibe el usuario (sacado del token firmado) y devuelve datos simples (dict),
así un agente nunca puede ver la biblioteca de otra persona.
"""

from django.db.models import Count, Q

from ..models import Anotacion, Libro, Prestamo
from . import estadisticas

LIMITE = 25


class NoEncontrado(Exception):
    pass


def _libro(l):
    prestamo = next((p for p in l.prestamos.all() if p.devuelto_el is None), None)
    resena = getattr(l, "resena", None)
    return {
        "id": l.pk, "titulo": l.titulo, "autores": l.autores, "genero": l.genero,
        "estado": l.get_estado_display(), "paginas": l.paginas, "pagina_actual": l.pagina_actual,
        "progreso": l.progreso, "calificacion": resena.calificacion if resena else None,
        "anotaciones": getattr(l, "n_anotaciones", None),
        "compartido_con": prestamo.persona if prestamo else None,
    }


def _prestamo(p):
    return {
        "libro": p.libro.titulo, "libro_id": p.libro_id, "persona": p.persona, "contacto": p.contacto,
        "compartido_el": p.prestado_el, "devolver_el": p.devolver_el, "devuelto_el": p.devuelto_el,
        "dias": p.dias, "vencido": p.vencido,
    }


def buscar_libros(usuario, q="", estado="", genero=""):
    qs = (Libro.objects.filter(propietario=usuario)
          .select_related("resena").prefetch_related("prestamos")
          .annotate(n_anotaciones=Count("anotaciones")))
    q = (q or "").strip()
    if q:
        qs = qs.filter(Q(titulo__icontains=q) | Q(autores__icontains=q) | Q(isbn__icontains=q))
    if estado in Libro.Estado.values:
        qs = qs.filter(estado=estado)
    if (genero or "").strip():
        qs = qs.filter(genero__iexact=genero.strip())
    total = qs.count()
    return {"total": total, "mostrando": min(total, LIMITE), "libros": [_libro(l) for l in qs[:LIMITE]]}


def ver_libro(usuario, pk):
    l = (Libro.objects.filter(propietario=usuario, pk=pk)
         .select_related("resena").prefetch_related("prestamos", "anotaciones")
         .annotate(n_anotaciones=Count("anotaciones")).first())
    if l is None:
        raise NoEncontrado("No existe ese libro en la biblioteca.")
    datos = _libro(l)
    datos.update({
        "descripcion": l.descripcion[:1500], "isbn": l.isbn, "editorial": l.editorial, "anio": l.anio,
        "resena": getattr(getattr(l, "resena", None), "texto", ""),
        "notas": [{"pagina": n.pagina, "texto": n.texto} for n in l.anotaciones.all()[:40]],
        "historial_compartido": [_prestamo(p) for p in l.prestamos.all()],
        "resumen_ia": l.resumen_ia,
    })
    return datos


def libros_compartidos(usuario, todos=False):
    qs = Prestamo.objects.filter(libro__propietario=usuario).select_related("libro")
    if not todos:
        qs = qs.filter(devuelto_el__isnull=True)
    return {"compartidos": [_prestamo(p) for p in qs[:50]]}


def buscar_anotaciones(usuario, q=""):
    qs = Anotacion.objects.filter(libro__propietario=usuario).select_related("libro")
    q = (q or "").strip()
    if q:
        qs = qs.filter(Q(texto__icontains=q) | Q(libro__titulo__icontains=q))
    return {"anotaciones": [
        {"libro": n.libro.titulo, "libro_id": n.libro_id, "pagina": n.pagina, "texto": n.texto, "fecha": n.creado}
        for n in qs[:30]
    ]}


def resumen_biblioteca(usuario):
    datos = estadisticas.resumen(usuario)
    datos["generos"] = dict(estadisticas.generos(usuario, limite=30))
    return datos


def agregar_libro(usuario, titulo, autores="", isbn=""):
    from . import ia  # evita importación circular
    return ia.agregar_libro(usuario, str(titulo or ""), str(autores or ""), str(isbn or ""))
