# Arquitectura

- **Django 5.2 + SQLite**, plantillas Django y CSS propio (sin framework CSS). Tipografía del sistema.
- **Servicios** (`biblioteca/services/`): `isbn` (validación), `catalogo` (Open Library → Google Books),
  `prestamos` (reglas de préstamo), `estadisticas` (cálculos del panel). Las vistas solo orquestan.
- **Escáner**: `html5-qrcode` 2.3.8 (CDN) lee EAN-13 con la cámara trasera y redirige a
  `/libros/nuevo/?isbn=…`, donde el servidor valida, busca en el catálogo y precarga el formulario.
- **Gráficos**: Chart.js 4.4.1 (CDN).
- **Diagrama**: [docs/entrega-arquitectura/arquitectura.png](../docs/entrega-arquitectura/arquitectura.png) (editable en `arquitectura.drawio`).
- **IA (fase 2)**: Django llama a webhooks de **n8n** (en Docker, gratis) con un LLM gratuito (Gemini 3.5 Flash
  en capa gratuita u Ollama local), como el Lab 14: Basic LLM Chain + Structured Output Parser para las 5 tareas
  (clasificar, resumir, reseña, sinopsis, completar datos).
- **Multiagentes**: el asistente es un equipo de agentes en n8n. Un **agente coordinador** (con memoria) delega en
  4 **especialistas** (*AI Agent Tool*): bibliotecario, compartidos, catalogador y recomendador. Cada uno tiene su
  modelo y solo las herramientas de su rol. Detalle en [n8n/README.md](../n8n/README.md#multiagentes-y-mcp).
- **MCP**: `biblioteca/mcp.py` es un servidor **Model Context Protocol** (Streamable HTTP, JSON-RPC 2.0) con 6
  herramientas (`biblioteca/services/herramientas.py`, la misma lógica que la API `/api/ia/`). Los especialistas se
  conectan con el nodo *MCP Client Tool*; también sirve para Claude Desktop o Claude Code. Contrato en [api.md](api.md).
- **Diseño**: estilo «librero». Tipografía del sistema (Segoe UI en Windows, San Francisco en iPhone, Roboto en
  Android), base blanca y lila con colores de lomo de libro (coral, azul, verde, mostaza). Los libros se dibujan
  con tapa, páginas y cinta; las categorías son libros; las anotaciones son tarjetas tipo diario. Tres columnas
  en escritorio; en el celular, barra de navegación inferior.
