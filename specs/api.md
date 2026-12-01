# API (contratos)

Ex Libris tiene tres interfaces para la IA. Todas son JSON en UTF-8.

| Interfaz | Quién llama | Para qué |
|---|---|---|
| Webhooks de n8n | Django → n8n | Pedir una tarea de IA o una respuesta del multiagente |
| Servidor MCP `/mcp/` | Agentes de n8n (y cualquier cliente MCP) → Django | Herramientas sobre la biblioteca |
| API REST `/api/ia/` | Herramientas HTTP → Django | Las mismas consultas en REST (compatibilidad con el agente anterior) |

## 1. Autenticación (MCP y `/api/ia/`)

Token firmado por Django (`django.core.signing`, sal `exlibris.ia.token`) con el id de la persona y su duración.
- Por defecto caduca a los **15 minutos** (`IA_TOKEN_MINUTOS`). `python manage.py token_mcp <usuario> --horas N`
  genera uno de hasta **7 días** para un cliente MCP propio.
- Se envía como `Authorization: Bearer <token>`, cabecera `X-ExLibris-Token` o parámetro `?token=`.
- Sin token, o con un token inválido o caducado: **401**. Todas las consultas se filtran por la persona del token.

## 2. Webhooks de n8n (Django → n8n)

Base: `N8N_URL` (por defecto `http://localhost:5678/webhook`). Cabecera opcional `X-ExLibris-Secret` si `N8N_SECRET`
está definido. Tiempo máximo: `N8N_TIMEOUT` (60 s). Si n8n falla, la app muestra «La IA no está disponible» (503 en las vistas JSON).

### `POST /exlibris-tarea`

| `tarea` | Envía | Responde |
|---|---|---|
| `clasificar` | `titulo`, `autores`, `descripcion`, `generos[]` | `{"genero": str, "etiquetas": [str]}` |
| `resumir` | `libro{}`, `anotaciones[{pagina, texto}]` | `{"resumen": str}` |
| `resena` | `libro{}`, `anotaciones[]`, `calificacion` | `{"resena": str}` |
| `descripcion` | `titulo`, `autores`, `genero` | `{"descripcion": str}` |
| `completar` | `titulo`, `autores`, `generos[]` | `{"autores", "editorial", "anio", "paginas", "genero", "descripcion", "isbn"}` |

Django valida todas las respuestas: el género debe estar en la lista, el año y las páginas en rangos posibles,
el ISBN con dígito de control correcto. Además quita las marcas de formato.

### `POST /exlibris-agente` (multiagente)

```json
{"mensaje": "¿Qué libros tengo compartidos?", "sesion": "exlibris-1-abc", "token": "…",
 "api": "http://host/api/ia", "mcp": "http://host/mcp/?token=…",
 "persona": {"nombre": "Ana", "tratamiento": "Lectora"}}
```
Responde `{"respuesta": "texto en Markdown simple"}`. Django quita los «(ID: n)» que se escapen.

## 3. Servidor MCP — `POST /mcp/`

Transporte *Streamable HTTP* sin estado, **JSON-RPC 2.0**. Versiones aceptadas: `2025-06-18` (preferida),
`2025-03-26` y `2024-11-05`. Admite un mensaje o una lista de mensajes. Responde `application/json`.
`GET /mcp/` → 405 (no abre flujo SSE). Si llega una cabecera `Origin` de un host fuera de `ALLOWED_HOSTS` → 403.

| Método | Resultado |
|---|---|
| `initialize` | `protocolVersion`, `capabilities.tools`, `serverInfo {name: "exlibris"}`, `instructions` |
| `notifications/initialized` | sin respuesta (HTTP 202) |
| `ping` | `{}` |
| `tools/list` | las 6 herramientas con `inputSchema` (JSON Schema) y `annotations` |
| `tools/call` | `{"content": [{"type": "text", "text": "<json>"}], "structuredContent": {...}, "isError": false}` |

Errores JSON-RPC: `-32700` cuerpo que no es JSON · `-32600` petición inválida · `-32601` método no disponible ·
`-32602` herramienta desconocida · `-32001` token inválido (HTTP 401). Si una herramienta falla (libro de otra persona,
faltan datos) se devuelve `isError: true` con el motivo en el texto.

### Herramientas

| Herramienta | Argumentos | Devuelve | Escribe |
|---|---|---|---|
| `buscar_libros` | `q?`, `estado?` (`por_leer`/`leyendo`/`leido`), `genero?` | `total`, `mostrando`, `libros[]` (máx. 25) | no |
| `ver_libro` | `id` (obligatorio) | detalle, reseña, notas (máx. 40), historial de compartidos, resumen IA | no |
| `libros_compartidos` | `todos?` (bool) | `compartidos[]`: libro, persona, días, fecha de devolución, vencido | no |
| `buscar_anotaciones` | `q?` | `anotaciones[]` (máx. 30): libro, página, texto, fecha | no |
| `resumen_biblioteca` | — | totales, por estado, páginas leídas, calificación media, `generos{}` | no |
| `agregar_libro` | `titulo` (obligatorio), `autores?`, `isbn?` | `creado`, `libro{}`, `mensaje` (no duplica) | **sí** |

## 4. API REST `/api/ia/` (misma lógica que MCP)

| Método y ruta | Equivale a |
|---|---|
| `GET /api/ia/libros/?q=&estado=&genero=` | `buscar_libros` |
| `GET /api/ia/libros/<id>/` | `ver_libro` (404 si no es de la persona) |
| `GET /api/ia/compartidos/?todos=1` | `libros_compartidos` |
| `GET /api/ia/anotaciones/?q=` | `buscar_anotaciones` |
| `GET /api/ia/resumen/` | `resumen_biblioteca` |
| `POST /api/ia/libros/agregar/` `{titulo, autores, isbn}` | `agregar_libro` (201 si se creó, 200 si ya existía, 400 sin título) |

## 5. Endpoints JSON de la interfaz (con sesión y CSRF)

`POST /libros/completar-datos/` · `/ia/clasificar/` · `/ia/descripcion/` · `/ia/agente/` · `/ia/libros/<id>/resena/`
y `POST /ia/libros/<id>/resumir/` (formulario). Requieren haber iniciado sesión; los errores de la IA responden 503 con `{"error"}`.
