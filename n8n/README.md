# Ex Libris · IA con n8n (fase 2)

La app no llama al modelo de IA directamente. Envía cada tarea a un **webhook de n8n** y n8n usa un LLM gratuito:
**Google Gemini** (capa gratuita, con API key) u **Ollama** (modelo local, sin key). Es la misma idea del Lab 14.

```
Ex Libris (Django) ──POST──▶ n8n /webhook/exlibris-tarea  ──▶ Switch ──▶ Cadena LLM + Parser ──▶ JSON
                   ──POST──▶ n8n /webhook/exlibris-agente ──▶ MULTIAGENTE ──▶ JSON
                                                              Agente coordinador (memoria)
                                                               ├─ agente_biblioteca    ─┐
                                                               ├─ agente_compartidos   ─┤ cada especialista: su modelo
                                                               ├─ agente_catalogador   ─┤ + «MCP Client Tool»
                                                               └─ agente_recomendador  ─┘
                                                                          │ MCP (Streamable HTTP, token firmado)
                         ◀──POST /mcp/  tools/list · tools/call ──────────┘ servidor MCP de Ex Libris (Django)
```

| Archivo | Qué hace |
|---|---|
| `exlibris-tareas.json` | **Clasificar** un libro (género de la lista + etiquetas), **resumir** las anotaciones, **borrador de reseña**, **escribir sinopsis** y **completar datos** (con título y autor). Switch por `tarea` → 5 *Basic LLM Chain* con *Structured Output Parser* → *Respond to Webhook*. |
| `exlibris-agente.json` | **Multiagente «Pregúntale a tu biblioteca»**: un *AI Agent* **coordinador** (con memoria) delega en 4 **agentes especialistas** (*AI Agent Tool*), cada uno con su modelo y un *MCP Client Tool* conectado al **servidor MCP de Ex Libris** con solo las herramientas de su rol. Ver «Multiagentes y MCP». |
| `*-ollama.json` | Los mismos workflows con **Ollama** en lugar de Gemini. |
| `generar_workflows.py` | Script que genera los cuatro JSON (prompts, esquemas y lista de géneros salen del código de la app). |

## Puesta en marcha (gratis)

1. **Instala y abre n8n** en tu PC (n8n 2.x necesita **Node.js 24 o superior**; revisa con `node -v`):
   ```powershell
   npx n8n
   ```
   Se abre en http://localhost:5678. La primera vez te pide crear una cuenta local.
2. **Importa los workflows**: *Create workflow* → menú `⋯` (junto al nombre) → **Import ▸ From File…** → `exlibris-tareas.json`.
   n8n 2.x muestra la ventana **«Importing this from an AI tool?»**: pulsa **Skip** y entonces aparecen los nodos
   (si cierras con la ✕ o la ignoras, el lienzo queda vacío). Repite con `exlibris-agente.json` en otro workflow.
   Alternativa: abre el `.json` en VS Code, copia todo (Ctrl + A, Ctrl + C), haz clic en el lienzo vacío y pega (Ctrl + V).
   Último recurso con Docker (importa por línea de comandos y luego recarga n8n con F5):
   ```powershell
   docker cp n8n\exlibris-tareas.json n8n:/tmp/tareas.json
   docker exec n8n n8n import:workflow --input=/tmp/tareas.json
   ```
3. **Conecta el modelo** (en cada nodo con el triángulo rojo ⚠):
   - **Gemini**: abre el nodo → *Credential* → *Create new* → pega tu API key de https://aistudio.google.com/apikey.
     El modelo es `gemini-3.5-flash` (estable). Evita el más nuevo (`gemini-3.8-flash`): suele responder 503 por saturación y n8n se queda minutos reintentando. Si `3.5-flash` también da 503, usa `gemini-3.5-flash-lite`.
   - **Ollama** (alternativa): instala https://ollama.com, ejecuta `ollama pull llama3.2` e importa los archivos `-ollama`.
4. **Activa** cada workflow con el botón **Publish** (arriba a la derecha). Sin publicar, los webhooks no responden.
5. **Arranca Ex Libris** normalmente (`python manage.py runserver`). Por defecto busca n8n en
   `http://localhost:5678/webhook`. Si usas otra dirección:
   ```powershell
   $env:N8N_URL = "http://localhost:5678/webhook"
   $env:EXLIBRIS_API_URL = "http://localhost:8000"   # dirección con la que n8n llega a Django
   python manage.py runserver
   ```

## Opción con Docker (recomendada en Windows)

Docker trae su propio Node, así que no hay problemas de versiones.

1. Instala **Docker Desktop** (`winget install Docker.DockerDesktop`), reinicia la PC y abre Docker Desktop
   hasta que diga *Engine running*.
2. Arranca n8n (los datos quedan en el volumen `n8n_data` y se conservan entre reinicios):
   ```powershell
   docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n --add-host=host.docker.internal:host-gateway docker.n8n.io/n8nio/n8n
   ```
3. Arranca Django **escuchando en todas las interfaces** e indicando cómo lo encuentra n8n:
   ```powershell
   $env:EXLIBRIS_API_URL = "http://host.docker.internal:8000"
   python manage.py runserver 0.0.0.0:8000
   ```
   Dentro del contenedor, `localhost` es el propio contenedor: por eso las herramientas del agente usan
   `host.docker.internal`. Django sigue llamando a n8n en `http://localhost:5678` (el puerto está publicado).
4. Con **Ollama** en Docker, la credencial de Ollama en n8n debe usar `http://host.docker.internal:11434`.

## Multiagentes y MCP

### El equipo de agentes (`exlibris-agente.json`)

| Agente | Rol | Herramientas MCP que puede usar |
|---|---|---|
| **Agente coordinador** | Entiende la pregunta, decide a qué especialista(s) delegar y redacta la respuesta final. No toca los datos. Tiene la memoria de la conversación. | — (sus «herramientas» son los 4 especialistas) |
| **agente_biblioteca** (bibliotecario) | Libros, estados, progreso, reseñas, anotaciones y estadísticas | `buscar_libros`, `ver_libro`, `buscar_anotaciones`, `resumen_biblioteca` |
| **agente_compartidos** | Quién tiene cada libro, desde hace cuántos días, si ya debía volver | `libros_compartidos`, `buscar_libros` |
| **agente_catalogador** | Registra libros nuevos (no duplica) | `agregar_libro`, `buscar_libros` |
| **agente_recomendador** | Qué leer después según géneros, autores y calificaciones | `resumen_biblioteca`, `buscar_libros` |

Cada especialista tiene **su propio modelo** (5 nodos de modelo en total) y **solo las herramientas de su rol**
(principio de mínimo privilegio): por ejemplo, solo el catalogador puede escribir. Si una pregunta toca varios temas
(«¿qué tengo compartido y qué me recomiendas?») el coordinador consulta a varios especialistas y combina las respuestas.

### El servidor MCP de Ex Libris (`/mcp/`)

Django expone las herramientas de la biblioteca con el **Model Context Protocol** (transporte *Streamable HTTP*,
especificación 2025-06-18, JSON-RPC 2.0): `initialize`, `tools/list`, `tools/call` y `ping`
(código en `biblioteca/mcp.py`). Lo usan los agentes de n8n (nodo *MCP Client Tool*), pero sirve para **cualquier
cliente MCP**, por ejemplo Claude Desktop o Claude Code:

```powershell
python manage.py token_mcp demo --horas 8      # muestra el token y el comando listo para copiar
claude mcp add --transport http exlibris http://localhost:8000/mcp/ --header "Authorization: Bearer <token>"
```

- **Autenticación**: el mismo token firmado del agente (`Authorization: Bearer`, cabecera `X-ExLibris-Token` o `?token=`).
  Desde n8n va en la URL porque cada pregunta lleva el token de su persona y el nodo MCP solo admite credenciales fijas.
- Si llega una cabecera `Origin` de un sitio que no está en `ALLOWED_HOSTS`, responde 403 (protección contra *DNS rebinding*).
- Probado con el **cliente MCP oficial** (SDK de Python `mcp`) y con n8n 2.49: ver «Cómo se probó».

### Cómo actualizarlo en tu n8n

1. `git pull` y reimporta el agente:
   ```powershell
   docker cp n8n\exlibris-agente.json n8n:/tmp/agente.json
   docker exec n8n n8n import:workflow --input=/tmp/agente.json
   ```
2. En n8n (F5 → Overview) al workflow viejo **«Ex Libris · Agente»** hazle **Unpublish** (usa el mismo webhook).
3. Abre **«Ex Libris · Multiagente (coordinador + especialistas, MCP)»**: en los **5 nodos «Modelo (…)»** elige tu
   credencial de Gemini y `models/gemini-3.5-flash`. Los nodos «MCP Ex Libris (…)» no necesitan credencial.
4. **Ctrl + S** y **Publish**. Django debe estar con `runserver 0.0.0.0:8000` y `EXLIBRIS_API_URL` como siempre.

Cada pregunta hace varias llamadas al modelo (coordinador + especialista), así que tarda un poco más y gasta más
del límite gratuito de Gemini que el agente único.

## Dónde aparece la IA en la app

| Pantalla | Botón | Qué hace |
|---|---|---|
| Agregar / editar libro | **Sugerir con IA** (junto a Género) | Elige el género de la lista y propone etiquetas. Tú decides si lo dejas. |
| Ficha del libro · Mi reseña | **Sugerir borrador con IA** | Escribe un borrador según tus anotaciones y tus estrellas. No se guarda hasta que pulses «Guardar reseña». |
| Ficha del libro · Anotaciones | **Resumir con IA** | Agrupa tus notas por temas y guarda el resumen (con fecha). |
| Menú · **Asistente IA** y caja del inicio | Chat | El **equipo de agentes** responde preguntas como «¿A quién le presté Rayuela?» y puede agregar libros, consultando tu biblioteca por MCP. |

Si n8n está apagado, la app sigue funcionando y muestra «La IA no está disponible. ¿Está encendido n8n?».

## Seguridad

- Los agentes solo ven la biblioteca de quien pregunta y la **única acción de escritura** es `agregar_libro` (no edita ni borra),
  que solo tiene el agente catalogador. Cada pregunta lleva un token firmado por Django que identifica a la persona y
  **caduca a los 15 minutos** (`token_mcp` puede generar uno de hasta 7 días para un cliente MCP propio).
  Las rutas `/api/ia/` son de lectura (GET), salvo `POST /api/ia/libros/agregar/`; en MCP, `agregar_libro` está marcada
  `readOnlyHint: false`.
- Opcional: define `N8N_SECRET` y Django enviará la cabecera `X-ExLibris-Secret`; en el nodo Webhook activa
  *Authentication → Header Auth* con ese mismo valor.
- La API key de Gemini vive solo en n8n (credenciales), nunca en el código ni en la app.

## Cómo se probó

- 24 pruebas automáticas en `biblioteca/tests/test_ia.py` (n8n simulado): normalización de respuestas, errores, límites
  de texto, token caducado, aislamiento entre usuarios y que la API sea de solo lectura.
- Los workflows se importaron en **n8n 2.49** sin errores de configuración (`docs/capturas/n8n/`).
- Prueba de punta a punta con n8n real y un servidor que imita a Ollama: la app clasificó, resumió, generó el borrador
  y el agente llamó a la herramienta `libros_compartidos`, que pidió `/api/ia/compartidos/` a Django con el token y
  recibió los datos (`docs/capturas/desk-asistente-prueba.png`). Las tareas ya se probaron con Gemini real.
- **Multiagente + MCP** (1 de diciembre): 11 pruebas en `biblioteca/tests/test_mcp.py` (protocolo, errores JSON-RPC, lotes,
  token caducado, origen, aislamiento entre personas). El **cliente MCP oficial** (SDK de Python) inició sesión, listó las
  6 herramientas y llamó a `resumen_biblioteca` y `buscar_libros`. Con **n8n 2.49** real y un modelo simulado:
  «¿Qué libros tengo compartidos?» → coordinador → `agente_compartidos` → MCP `libros_compartidos` → datos reales;
  «Agrega Cien años de soledad» → coordinador → `agente_catalogador` → MCP `agregar_libro` → el libro quedó guardado.
  Captura del lienzo: `docs/capturas/n8n/multiagente.png`. Falta probarlo con Gemini real.
