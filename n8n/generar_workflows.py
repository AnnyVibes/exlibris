"""Genera los workflows de n8n de Ex Libris (fase 2) listos para importar.

  python n8n/generar_workflows.py

Crea cuatro archivos en n8n/:
  exlibris-tareas.json         Tareas de IA con Google Gemini (clasificar, resumir, reseña, sinopsis, completar datos)
  exlibris-agente.json         Multiagente «Pregúntale a tu biblioteca»: coordinador + 4 especialistas que usan
                               las herramientas de Ex Libris por MCP (servidor /mcp/ de Django)
  exlibris-tareas-ollama.json  Igual que el primero, con Ollama (modelo local, sin API key)
  exlibris-agente-ollama.json  Igual que el segundo, con Ollama
"""

import copy
import json
import sys
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from biblioteca.services.generos import GENEROS  # noqa: E402

GEMINI = {"parameters": {"modelName": "models/gemini-3.5-flash", "options": {"temperature": 0.3}},
          "type": "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", "typeVersion": 1}
OLLAMA = {"parameters": {"model": "llama3.2", "options": {"temperature": 0.3}},
          "type": "@n8n/n8n-nodes-langchain.lmChatOllama", "typeVersion": 1}


def modelo(nombre, id_, pos, base):
    n = copy.deepcopy(base)
    n.update({"id": id_, "name": nombre, "position": pos})
    return n


def webhook(ruta, pos):
    return {"parameters": {"httpMethod": "POST", "path": ruta, "responseMode": "responseNode", "options": {}},
            "id": f"w-{ruta}", "name": "Webhook", "type": "n8n-nodes-base.webhook", "typeVersion": 2,
            "position": pos, "webhookId": ruta}


def responder(nombre, id_, cuerpo, pos):
    return {"parameters": {"respondWith": "json", "responseBody": cuerpo, "options": {}},
            "id": id_, "name": nombre, "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": pos}


def cadena(nombre, id_, prompt, pos):
    return {"parameters": {"promptType": "define", "text": prompt, "hasOutputParser": True},
            "id": id_, "name": nombre, "type": "@n8n/n8n-nodes-langchain.chainLlm", "typeVersion": 1.5, "position": pos}


def parser(nombre, id_, esquema, pos):
    return {"parameters": {"schemaType": "manual", "inputSchema": json.dumps(esquema, ensure_ascii=False, indent=1)},
            "id": id_, "name": nombre, "type": "@n8n/n8n-nodes-langchain.outputParserStructured",
            "typeVersion": 1.2, "position": pos}


# ------------------------------------------------------------------ Tareas
P_CLASIFICAR = """=Eres bibliotecaria. Clasifica este libro.

Título: {{ $json.body.titulo }}
Autor(es): {{ $json.body.autores || "desconocido" }}
Descripción: {{ $json.body.descripcion || "sin descripción" }}

Reglas:
- "genero": elige EXACTAMENTE uno de esta lista (copia el texto tal cual): {{ $json.body.generos.join(" | ") }}
- "etiquetas": de 3 a 5 palabras o frases cortas en español y en minúsculas que describan temas, época o estilo.
- Si no conoces el libro, deduce por el título y el autor. No inventes datos."""

P_RESUMIR = """=Estas son las anotaciones que una persona escribió mientras leía «{{ $json.body.libro.titulo }}» de {{ $json.body.libro.autores || "autor desconocido" }}:

{{ $json.body.anotaciones.map(n => (n.pagina ? "[p. " + n.pagina + "] " : "- ") + n.texto).join("\\n") }}

Escribe en "resumen" un resumen en español de 2 a 4 párrafos cortos que agrupe las ideas por temas.
Usa solo lo que está en las anotaciones (no agregues datos del libro que la persona no escribió) y habla de «tus notas»."""

P_RESENA = """=Redacta un borrador de reseña personal, en primera persona y en español, del libro «{{ $json.body.libro.titulo }}» de {{ $json.body.libro.autores || "autor desconocido" }}.
Calificación que le dio la persona: {{ $json.body.calificacion ? $json.body.calificacion + " de 5 estrellas" : "sin calificar" }}.
Sus anotaciones:
{{ $json.body.anotaciones.length ? $json.body.anotaciones.map(n => "- " + n.texto).join("\\n") : "(no tiene anotaciones)" }}

Escribe en "resena" entre 80 y 150 palabras, con un tono acorde a la calificación, basándote en sus anotaciones.
Si no hay anotaciones, escribe una reseña breve y general sin inventar detalles de la trama."""

P_DESCRIPCION = """=Escribe la sinopsis del libro «{{ $json.body.titulo }}» de {{ $json.body.autores || "autor desconocido" }}{{ $json.body.genero ? " (" + $json.body.genero + ")" : "" }}.

En "descripcion": entre 60 y 110 palabras, en español, en tercera persona, como la contraportada de un libro.
Sin spoilers del final. Si no conoces bien este libro, escribe una descripción general y prudente basada en el título,
el autor y el género, sin inventar nombres de personajes ni detalles concretos de la trama."""

P_COMPLETAR = """=Eres bibliotecaria. Completa la ficha del libro «{{ $json.body.titulo }}»{{ $json.body.autores ? " de " + $json.body.autores : "" }}.

Devuelve los datos de la edición en español más conocida (si no existe en español, la edición original):
- "autores": nombre completo del autor o autores, separados por coma.
- "editorial": nombre de la editorial de esa edición.
- "anio": año de publicación de esa edición (número). 0 si no lo sabes.
- "paginas": número de páginas de esa edición (número aproximado). 0 si no lo sabes.
- "genero": EXACTAMENTE uno de esta lista (copia el texto tal cual): {{ $json.body.generos.join(" | ") }}
- "descripcion": sinopsis de 60 a 110 palabras, en español, como la contraportada, sin spoilers del final.
- "isbn": el ISBN-13 de esa edición SOLO si lo conoces con seguridad; si no, "" (nunca lo inventes).
Si no conoces un dato, déjalo vacío ("" o 0). No inventes nombres de personajes ni detalles de la trama."""

ESQ_COMPLETAR = {"type": "object", "properties": {
    "autores": {"type": "string"}, "editorial": {"type": "string"}, "anio": {"type": "integer"},
    "paginas": {"type": "integer"}, "genero": {"type": "string"}, "descripcion": {"type": "string"},
    "isbn": {"type": "string"}},
    "required": ["autores", "editorial", "anio", "paginas", "genero", "descripcion", "isbn"]}

ESQ_DESCRIPCION = {"type": "object", "properties": {"descripcion": {"type": "string"}}, "required": ["descripcion"]}

ESQ_CLASIFICAR = {"type": "object", "properties": {
    "genero": {"type": "string", "enum": GENEROS},
    "etiquetas": {"type": "array", "items": {"type": "string"}, "maxItems": 5}},
    "required": ["genero", "etiquetas"]}
ESQ_RESUMIR = {"type": "object", "properties": {"resumen": {"type": "string"}}, "required": ["resumen"]}
ESQ_RESENA = {"type": "object", "properties": {"resena": {"type": "string"}}, "required": ["resena"]}


def regla(id_, valor):
    return {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                           "conditions": [{"id": id_, "leftValue": "={{ $json.body.tarea }}", "rightValue": valor,
                                           "operator": {"type": "string", "operation": "equals"}}],
                           "combinator": "and"},
            "renameOutput": True, "outputKey": valor}


def tareas(base):
    nodos = [
        webhook("exlibris-tarea", [0, 200]),
        {"parameters": {"rules": {"values": [regla("r1", "clasificar"), regla("r2", "resumir"), regla("r3", "resena"), regla("r4", "descripcion"), regla("r5", "completar")]},
                        "options": {}},
         "id": "n-switch", "name": "Switch (tarea)", "type": "n8n-nodes-base.switch", "typeVersion": 3.2, "position": [220, 200]},
        cadena("Clasificar libro", "c-clas", P_CLASIFICAR, [500, 0]),
        cadena("Resumir anotaciones", "c-res", P_RESUMIR, [500, 300]),
        cadena("Borrador de reseña", "c-resena", P_RESENA, [500, 600]),
        cadena("Escribir sinopsis", "c-desc", P_DESCRIPCION, [500, 900]),
        cadena("Completar datos", "c-comp", P_COMPLETAR, [500, 1200]),
        modelo("Modelo (clasificar)", "m-clas", [440, 160], base),
        modelo("Modelo (resumir)", "m-res", [440, 460], base),
        modelo("Modelo (reseña)", "m-resena", [440, 760], base),
        modelo("Modelo (sinopsis)", "m-desc", [440, 1060], base),
        modelo("Modelo (completar)", "m-comp", [440, 1360], base),
        parser("Parser (clasificar)", "p-clas", ESQ_CLASIFICAR, [640, 160]),
        parser("Parser (resumir)", "p-res", ESQ_RESUMIR, [640, 460]),
        parser("Parser (reseña)", "p-resena", ESQ_RESENA, [640, 760]),
        parser("Parser (sinopsis)", "p-desc", ESQ_DESCRIPCION, [640, 1060]),
        parser("Parser (completar)", "p-comp", ESQ_COMPLETAR, [640, 1360]),
        responder("Responder a Ex Libris", "n-resp", "={{ JSON.stringify($json.output) }}", [900, 300]),
    ]
    conexiones = {
        "Webhook": {"main": [[{"node": "Switch (tarea)", "type": "main", "index": 0}]]},
        "Switch (tarea)": {"main": [[{"node": "Clasificar libro", "type": "main", "index": 0}],
                                    [{"node": "Resumir anotaciones", "type": "main", "index": 0}],
                                    [{"node": "Borrador de reseña", "type": "main", "index": 0}],
                                    [{"node": "Escribir sinopsis", "type": "main", "index": 0}],
                                    [{"node": "Completar datos", "type": "main", "index": 0}]]},
    }
    for cadena_, mod, par in (("Clasificar libro", "Modelo (clasificar)", "Parser (clasificar)"),
                              ("Resumir anotaciones", "Modelo (resumir)", "Parser (resumir)"),
                              ("Borrador de reseña", "Modelo (reseña)", "Parser (reseña)"),
                              ("Escribir sinopsis", "Modelo (sinopsis)", "Parser (sinopsis)"),
                              ("Completar datos", "Modelo (completar)", "Parser (completar)")):
        conexiones[cadena_] = {"main": [[{"node": "Responder a Ex Libris", "type": "main", "index": 0}]]}
        conexiones[mod] = {"ai_languageModel": [[{"node": cadena_, "type": "ai_languageModel", "index": 0}]]}
        conexiones[par] = {"ai_outputParser": [[{"node": cadena_, "type": "ai_outputParser", "index": 0}]]}
    return {"name": "Ex Libris · Tareas de IA", "nodes": nodos, "connections": conexiones, "settings": {}, "pinData": {}}


# ------------------------------------------------------------------ Multiagente
# Un agente coordinador recibe la pregunta y delega en 4 agentes especialistas (nodos «AI Agent Tool»).
# Cada especialista tiene su propio modelo y se conecta por MCP (nodo «MCP Client Tool») al servidor
# MCP de Ex Libris (/mcp/), del que solo usa las herramientas de su rol.
PERSONA = "{{ $('Webhook').item.json.body.persona.nombre }} ({{ $('Webhook').item.json.body.persona.tratamiento }})"
MCP_URL = "={{ $('Webhook').item.json.body.mcp }}"
REGLAS = """- Responde en español, breve y amable. Puedes usar **negrita** y listas con «*».
- En la app los préstamos se llaman «compartidos»: di siempre «compartido» (nunca «prestado»).
- Los «id» de los libros son internos: NUNCA los muestres.
- Nunca inventes libros, personas, fechas ni anotaciones: usa solo lo que devuelven las herramientas."""

COORDINADOR = f"""=Eres el COORDINADOR del equipo de agentes de «Ex Libris», la biblioteca personal de {PERSONA}.
Hoy es {{{{ $now.toFormat('dd/MM/yyyy') }}}}.

No tienes acceso directo a los datos: tu trabajo es entender lo que pide la persona, delegar en el agente
especialista adecuado y redactar la respuesta final con lo que te devuelvan.
- agente_biblioteca: qué libros tiene, estados, progreso, reseñas, anotaciones y estadísticas.
- agente_compartidos: libros compartidos, con quién, desde cuándo y si ya debían volver.
- agente_catalogador: agregar o registrar un libro nuevo (título, autor e ISBN).
- agente_recomendador: qué leer después, según lo que ya leyó y sus calificaciones.
Si la pregunta toca varios temas, consulta a varios especialistas. Pásales la petición completa y clara.
Si es un saludo o algo general, responde tú sin delegar.
{REGLAS}"""

ESPECIALISTAS = [
    ("agente_biblioteca", "Agente bibliotecario",
     "Especialista en la biblioteca de la persona: qué libros tiene, su estado (Por leer, Leyendo, Leído), progreso, "
     "calificaciones, reseñas, anotaciones y estadísticas. Pásale la pregunta completa.",
     f"""=Eres el AGENTE BIBLIOTECARIO de Ex Libris. Respondes al coordinador sobre la biblioteca de {PERSONA}.
Usa las herramientas MCP: buscar_libros, ver_libro (detalle por id), buscar_anotaciones y resumen_biblioteca.
Devuelve los datos encontrados de forma ordenada y concreta.
{REGLAS}""",
     ["buscar_libros", "ver_libro", "buscar_anotaciones", "resumen_biblioteca"]),
    ("agente_compartidos", "Agente de compartidos",
     "Especialista en los libros compartidos: quién tiene cada libro, desde hace cuántos días, cuándo debía volver "
     "y el historial de devoluciones.",
     f"""=Eres el AGENTE DE COMPARTIDOS de Ex Libris. Respondes al coordinador sobre los libros que {PERSONA} compartió.
Usa las herramientas MCP: libros_compartidos (todos=true para el historial) y buscar_libros.
Indica con quién está cada libro, cuántos días lleva y si la devolución está vencida.
{REGLAS}""",
     ["libros_compartidos", "buscar_libros"]),
    ("agente_catalogador", "Agente catalogador",
     "Especialista en registrar libros nuevos en la biblioteca. Pásale el título, el autor y el ISBN si la persona lo dio.",
     f"""=Eres el AGENTE CATALOGADOR de Ex Libris. Agregas libros a la biblioteca de {PERSONA}.
Usa la herramienta MCP agregar_libro con el título, el autor y el ISBN (si lo hay); la app busca la portada y los
datos en los catálogos y no duplica. Puedes usar buscar_libros para comprobar si ya estaba.
Al terminar informa el título, el autor y el ISBN registrados, o que ya existía.
{REGLAS}""",
     ["agregar_libro", "buscar_libros"]),
    ("agente_recomendador", "Agente recomendador",
     "Especialista en recomendar qué leer después según los géneros, lecturas y calificaciones de la persona.",
     f"""=Eres el AGENTE RECOMENDADOR de Ex Libris. Recomiendas lecturas a {PERSONA}.
Primero usa las herramientas MCP resumen_biblioteca y buscar_libros (estado leido) para conocer sus gustos:
géneros, autores y calificaciones. Luego sugiere 2 o 3 libros explicando por qué. Puedes sugerir libros que no
tiene, pero aclara cuáles ya están en su biblioteca (por ejemplo «Por leer») y cuáles no.
{REGLAS}""",
     ["resumen_biblioteca", "buscar_libros"]),
]


def multiagente(base):
    nodos = [
        webhook("exlibris-agente", [0, 0]),
        {"parameters": {"promptType": "define", "text": "={{ $json.body.mensaje }}",
                        "options": {"systemMessage": COORDINADOR, "maxIterations": 8}},
         "name": "Agente coordinador", "type": "@n8n/n8n-nodes-langchain.agent", "typeVersion": 3.1, "position": [300, 0]},
        modelo("Modelo (coordinador)", "", [120, 260], base),
        {"parameters": {"sessionIdType": "customKey", "sessionKey": "={{ $('Webhook').item.json.body.sesion }}", "contextWindowLength": 10},
         "name": "Memoria", "type": "@n8n/n8n-nodes-langchain.memoryBufferWindow", "typeVersion": 1.3, "position": [300, 260]},
        responder("Responder a Ex Libris", "", "={{ JSON.stringify({ respuesta: $json.output }) }}", [720, 0]),
    ]
    conexiones = {
        "Webhook": {"main": [[{"node": "Agente coordinador", "type": "main", "index": 0}]]},
        "Agente coordinador": {"main": [[{"node": "Responder a Ex Libris", "type": "main", "index": 0}]]},
        "Modelo (coordinador)": {"ai_languageModel": [[{"node": "Agente coordinador", "type": "ai_languageModel", "index": 0}]]},
        "Memoria": {"ai_memory": [[{"node": "Agente coordinador", "type": "ai_memory", "index": 0}]]},
    }
    for i, (nombre, rol, descripcion, sistema, herramientas) in enumerate(ESPECIALISTAS):
        x = 480 + i * 360
        nodos.append({"parameters": {
            "toolDescription": descripcion,
            "text": "={{ $fromAI('peticion', 'La petición completa que debe resolver este especialista', 'string') }}",
            "options": {"systemMessage": sistema, "maxIterations": 6}},
            "name": nombre, "type": "@n8n/n8n-nodes-langchain.agentTool", "typeVersion": 3, "position": [x, 260]})
        nodos.append(modelo(f"Modelo ({rol.split()[-1]})", "", [x - 80, 500], base))
        nodos.append({"parameters": {
            "endpointUrl": MCP_URL, "serverTransport": "httpStreamable", "authentication": "none",
            "include": "selected", "includeTools": herramientas, "options": {"timeout": 60000}},
            "name": f"MCP Ex Libris ({rol.split()[-1]})", "type": "@n8n/n8n-nodes-langchain.mcpClientTool",
            "typeVersion": 1.4, "position": [x + 80, 500]})
        conexiones[nombre] = {"ai_tool": [[{"node": "Agente coordinador", "type": "ai_tool", "index": 0}]]}
        conexiones[f"Modelo ({rol.split()[-1]})"] = {"ai_languageModel": [[{"node": nombre, "type": "ai_languageModel", "index": 0}]]}
        conexiones[f"MCP Ex Libris ({rol.split()[-1]})"] = {"ai_tool": [[{"node": nombre, "type": "ai_tool", "index": 0}]]}
    return {"name": "Ex Libris · Multiagente (coordinador + especialistas, MCP)", "nodes": nodos,
            "connections": conexiones, "settings": {"executionOrder": "v1"}, "pinData": {}}


def con_uuids(wf, archivo):
    """n8n usa UUID para los nodos y los webhooks: se generan estables a partir del nombre."""
    for n in wf["nodes"]:
        n["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"exlibris/{archivo}/{n['name']}"))
        if "webhookId" in n:
            n["webhookId"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"exlibris/webhook/{archivo}"))
    wf["meta"] = {"instanceId": "exlibris"}
    return wf


for archivo, wf in (("exlibris-tareas.json", tareas(GEMINI)), ("exlibris-agente.json", multiagente(GEMINI)),
                    ("exlibris-tareas-ollama.json", tareas(OLLAMA)), ("exlibris-agente-ollama.json", multiagente(OLLAMA))):
    if "ollama" in archivo:
        wf["name"] += " (Ollama)"
    con_uuids(wf, archivo)
    (AQUI / archivo).write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Generado", archivo)
