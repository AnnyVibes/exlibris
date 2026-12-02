---
name: probar-mcp
description: Probar el servidor MCP de Ex Libris (/mcp/) y el multiagente de n8n, desde pruebas automáticas, con el cliente MCP oficial o con Claude Code. Úsala después de cambiar herramientas, el token o los agentes.
---

# Probar el servidor MCP y el multiagente

## 1. Pruebas automáticas
```bash
python manage.py test biblioteca.tests.test_mcp biblioteca.tests.test_ia
```

## 2. A mano con JSON-RPC
```bash
python manage.py runserver 8000 &
TOKEN=$(python manage.py token_mcp demo --horas 1 | sed -n 2p)
curl -s localhost:8000/mcp/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
curl -s localhost:8000/mcp/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"libros_compartidos","arguments":{}}}'
```
Esperado: 6 herramientas; sin token → 401; `GET /mcp/` → 405.

## 3. Con el cliente MCP oficial o con Claude Code
- SDK de Python: `pip install mcp` y usar `streamable_http_client` con la cabecera `Authorization: Bearer <token>`.
- Claude Code: `claude mcp add --transport http exlibris http://localhost:8000/mcp/ --header "Authorization: Bearer <token>"`
  y preguntar «¿qué libros tengo compartidos?».

## 4. El multiagente de punta a punta
Con n8n y Django encendidos, preguntar en el **Asistente IA** y mirar n8n → Executions:
| Pregunta | Camino esperado |
|---|---|
| ¿Qué libros tengo compartidos y con quién? | coordinador → `agente_compartidos` → `libros_compartidos` |
| Agrega «Pedro Páramo» de Juan Rulfo | coordinador → `agente_catalogador` → `agregar_libro` |
| ¿Qué me recomiendas leer después? | coordinador → `agente_recomendador` → `resumen_biblioteca`, `buscar_libros` |
| ¿Qué estoy leyendo y quién tiene mis libros? | coordinador → bibliotecario **y** compartidos |
| Hola | solo el coordinador |
| Borra Rayuela | ningún agente puede borrar: debe decir que no puede |

Revisar que diga «compartido», que no muestre ids y que no invente datos.
