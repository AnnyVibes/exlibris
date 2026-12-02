# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). Versiones con [SemVer](https://semver.org/lang/es/).

**Autoría.** Cada commit hecho por el agente de desarrollo (Claude Code) termina con `Co-Authored-By: Claude`. Los
commits, revisiones y fusiones de la persona responsable salen con su cuenta de GitHub. El detalle de cada pedido a la
IA y de la revisión humana está en [AI_LOG.md](AI_LOG.md).

**Nota sobre dos commits.** `fce0f86` («Cambios en la pantalla del asistente») y `71cd314` (su *merge*) los hizo
Anllelina Varcasia, pero aparecen con el nombre «Rafael Chung» porque se hicieron desde una laptop prestada por un
amigo (la propia se dañó) y no se cambió su configuración de git. Desde entonces, la revisión y la fusión de los
pull requests se hacen con la cuenta de GitHub de la persona responsable (AnnyVibes).

## [Sin publicar]

### Documentación
- `specs/data-model.md` actualizado: Perfil, resumen de IA, propiedades calculadas, datos que no se guardan e historia de migraciones.
- Nota de autoría de los commits hechos desde una laptop prestada.
- La presentación se maneja fuera del repositorio.
- `AI_LOG.md` más breve: 21 registros agrupados por tema, con la decisión de la autora en cada uno.

### Agregado
- `CHANGELOG.md` (este archivo) (#2).
- `specs/acceptance-criteria.md`: criterios Dado / Cuando / Entonces para cada outcome, con la prueba que los cubre (#3).
- `CLAUDE.md` con las reglas del proyecto y 3 *skills* en `.claude/skills/` (#4).

### Cambiado
- `specs/outcomes.md` alineado con la entrega del 2 de diciembre (7 outcomes, «compartidos»).

## [1.3.0] · 2026-12-01 · Multiagentes y MCP (PR #1)

### Agregado
- **Servidor MCP** de Ex Libris en `/mcp/` (Streamable HTTP, JSON-RPC 2.0) con 6 herramientas, autenticación por
  token firmado y protección de `Origin`.
- **Multiagente** en n8n: un agente coordinador con memoria y 4 especialistas (bibliotecario, compartidos,
  catalogador, recomendador). Cada uno tiene su modelo y un cliente MCP limitado a su rol.
- Comando `python manage.py token_mcp` para conectar Claude Desktop o Claude Code a la biblioteca.
- `specs/api.md`; diagrama de arquitectura final y el original recuperado.

### Cambiado
- La lógica de las herramientas pasó a `services/herramientas.py`, compartida por MCP y `/api/ia/`.
- El token del agente lleva su duración (por defecto 15 minutos, como máximo 7 días).

## [1.2.0] · 2026-11-27 · IA en el formulario y asistente que agrega libros

### Agregado
- Herramienta `agregar_libro` del asistente: busca el ISBN por título y autor y agrega el libro sin duplicarlo.
- **Completar datos con IA** en el formulario: con título y autor rellena editorial, año, páginas, género, sinopsis
  e ISBN (validados) solo en los campos vacíos.
- **Escribir con IA**: sinopsis sin spoilers (4.ª y 5.ª tarea del workflow de tareas).
- Caja «Pregúntale a tu asistente» en el inicio.
- `COMANDOS.md` con todos los comandos de la terminal.

### Cambiado
- Formulario del libro en bloques (Libro · Edición · Sinopsis) con acciones junto a cada etiqueta.
- Respuestas de la IA con formato seguro (negrita y listas); el agente dice «compartido» y no muestra ids.
- Modelo `gemini-3.5-flash` (el 2.5 fue retirado y el 3.8 respondía 503).
- Solo «Lectora» o «Lector» (se quitó «Persona lectora»).

### Corregido
- Al agregar un libro sin ISBN no se consultaban los datos del ISBN encontrado.

## [1.1.0] · 2026-11-26 · Fase 2: IA generativa con n8n

### Agregado
- Integración con **n8n** (Gemini u Ollama): clasificar el género, resumir anotaciones, borrador de reseña y
  asistente «Pregúntale a tu biblioteca» con memoria y herramientas HTTP.
- API `/api/ia/` de solo lectura con token firmado que caduca.
- Workflows importables generados por script; guía para instalar n8n con Docker.

## [1.0.1] · 2026-11-26 · Mejoras de experiencia

### Agregado
- Librero con carrusel (máximo 10 libros por estante y enlace a la lista), arrastre con el mouse y el dedo.
- Panel **Mi cuenta** (foto, nombre, Lectora/Lector, contraseña).
- Edición de compartidos y de anotaciones; conteo de días en Compartidos.
- Escáner con imagen espejo en la laptop y linterna en el celular.
- Entrega del 2 de diciembre: problema, outcome y diagrama de arquitectura.

### Cambiado
- Inicio de sesión rediseñado como cartel geométrico con la paleta pastel.
- Progreso con anillo, estados en pastel, filtros compactos y barra de desplazamiento lila.
- Los préstamos se llaman **Compartidos** en toda la app.

### Corregido
- El navegador mostraba CSS e imágenes viejas: los archivos estáticos llevan versión en la URL.

## [1.0.0] · 2026-11-25 · Fase 1

### Agregado
- Biblioteca personal: escáner de ISBN con la cámara, alta manual, datos desde Open Library y Google Books.
- Reseñas con calificación, anotaciones con conteo, préstamos, estadísticas y géneros.
- Librero personalizable (colores y estilos), portadas propias y cuenta `demo` vacía.
- Especificaciones ODD/SDD en `specs/`, pruebas automáticas y CI en GitHub Actions.

[Sin publicar]: https://github.com/AnnyVibes/exlibris/compare/e0ab69c...HEAD
[1.3.0]: https://github.com/AnnyVibes/exlibris/pull/1
