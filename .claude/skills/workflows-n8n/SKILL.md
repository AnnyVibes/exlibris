---
name: workflows-n8n
description: Cambiar los workflows de n8n de Ex Libris (tareas de IA y multiagente) regenerándolos desde el script, y cómo reimportarlos en n8n con Docker. Úsala para cambiar un prompt, un modelo, un agente especialista o una herramienta MCP.
---

# Workflows de n8n

Los JSON de `n8n/` se **generan**; no los edites a mano.

## Dónde está cada cosa en `n8n/generar_workflows.py`
| Quiero cambiar | Variable o función |
|---|---|
| Modelo de Gemini u Ollama | `GEMINI`, `OLLAMA` |
| Prompt de una tarea | `P_CLASIFICAR`, `P_RESUMIR`, `P_RESENA`, `P_DESCRIPCION`, `P_COMPLETAR` (y su esquema `ESQ_…`) |
| Una tarea nueva | `tareas()`: regla del Switch + cadena + modelo + parser + conexiones; y su función en `biblioteca/services/ia.py` |
| Instrucciones del coordinador | `COORDINADOR` |
| Un especialista (rol, prompt, herramientas MCP) | `ESPECIALISTAS` (la lista de herramientas va a `includeTools`) |
| Reglas comunes de los agentes | `REGLAS` |

Si agregas una herramienta MCP, agrégala también en `biblioteca/mcp.py` (`HERRAMIENTAS`), su lógica en
`services/herramientas.py`, sus pruebas en `biblioteca/tests/test_mcp.py` y su fila en `specs/api.md`.

## Regenerar y comprobar
```bash
python n8n/generar_workflows.py
python -c "import json; [json.load(open(f'n8n/{f}')) for f in ['exlibris-tareas.json','exlibris-agente.json']]; print('JSON ok')"
```
Los ids de los nodos son UUID estables (salen del nombre): renombrar un nodo cambia su id.

## Reimportar en n8n (Windows, Docker)
```powershell
docker cp n8n\exlibris-agente.json n8n:/tmp/agente.json
docker exec n8n n8n import:workflow --input=/tmp/agente.json
```
Luego en n8n: elegir la credencial de Gemini en **cada** nodo «Modelo (…)», Ctrl + S y **Publish**. El workflow viejo
con el mismo webhook se despublica (Unpublish) y se archiva. Todo cambio de un workflow publicado necesita volver a Publish.

## Lo que ya aprendimos
- n8n 2.x necesita Node.js 24 o más (en Docker ya viene).
- n8n antepone el nombre del nodo MCP a cada herramienta (`MCP_Ex_Libris__compartidos__libros_compartidos`).
- Desde Docker, Django es `http://host.docker.internal:8000` (variable `EXLIBRIS_API_URL`) y debe correr en `0.0.0.0`.
- `gemini-2.5-flash` fue retirado (404) y `gemini-3.8-flash` respondía 503: usar `models/gemini-3.5-flash`.
