# AI Development Log · Ex Libris

Registro de los usos de IA que afectaron el desarrollo: qué se pidió, qué hizo la IA y qué decidió la autora.

**Autora:** Anllelina Varcasia · **Agente de desarrollo:** Claude (Claude Code, plan Pro).
**IA dentro de la app:** Google Gemini 3.5 Flash (capa gratuita) u Ollama, a través de n8n.

Las iteraciones de diseño de una misma pantalla se agrupan en una fila; el detalle de cada cambio está en los
commits, los issues (#9–#25) y el [CHANGELOG](CHANGELOG.md).

## Leyenda de decisión humana
✅ **Aceptada** · 🟡 **Modificada** por la autora · ❌ **Rechazada** · 🔴 **Error de la IA** detectado y corregido · ⏳ **Pendiente**

## Registro

| # | Fecha | Actividad | Qué se pidió | Qué hizo la IA | Decisión humana |
|---|---|---|---|---|---|
| 1 | 25 nov | Tema | ¿Es viable una app para escanear libros, con reseñas, anotaciones y préstamos? | Viable, pero sin IA no cumplía el objetivo del curso: propuso clasificar, resumir, redactar reseñas y un agente. Alineó el stack con los laboratorios (Django, n8n del Lab 14, ODD/SDD) | ✅ Tema aceptado con alcance explícito |
| 2 | 25 nov | Costos | ¿Puedo usar Claude dentro de la app? | Claude Pro no incluye la API (se paga aparte): Claude para desarrollar y Gemini gratuito u Ollama dentro de la app, con n8n instalado localmente | ✅ Decisión: costo $0 además de Claude Pro |
| 3 | 25 nov | Fase 1 | Crear el proyecto | Django con Libro, Reseña, Anotación y Préstamo; servicios de ISBN, catálogo, préstamos y estadísticas; escáner con html5-qrcode; 44 pruebas y CI | ✅ Probado por la autora en la PC y el celular |
| 4 | 25 nov | Pruebas | (Fase 1) ejecutar las pruebas | 1 de 44 falló: la prueba estaba mal planteada (el panel lateral muestra la última anotación en todas las páginas). También corrigió el buscador superior | 🔴 Error de la IA detectado por la ejecución |
| 5 | 25 nov | QA manual | Probar el escáner con un libro real | La IA no tiene salida a Open Library ni cámara: probó con respuestas simuladas. La autora escaneó libros reales con Cloudflare Tunnel | ✅ Verificado por la autora |
| 6 | 25 nov | Diseño | Estilo visual: referencias de Figma y Pinterest, tipografía de app de diario, paleta blanca y lila, estilo «librero» | Tipografía del sistema, libros dibujados con tapa, páginas y cinta, estantes y anotaciones como tarjetas de diario. Figma no fue accesible desde el entorno de la IA | 🟡 La autora fue ajustando colores, estados y textos (filas 7 y 8) |
| 7 | 25 nov | Auditoría UX/UI | Revisar botones, mensajes y contraste como especialista | Midió contraste WCAG: el degradado arcoíris tenía 1.8:1. Propuso violeta sólido (5.7:1), jerarquía de botones, foco visible y 44 px (`docs/auditoria-ux.md`) | 🟡 La autora **conservó el degradado** en Buscar y Escanear; se documentó como riesgo aceptado |
| 8 | 25–26 nov | Diseño | Paleta pastel, «Compartidos» en lugar de «préstamos», quitar «Abandonado», librero con colores y diseños, sección Géneros, mensajes en fucsia | Paleta lila, rosa y amarillo; librero con 2 estilos y 6 colores guardado por persona; migración que pasa «Abandonado» a «Por leer»; avisos con «Aceptar» | ✅ Aceptado tras varias iteraciones de la autora |
| 9 | 25–26 nov | Pruebas | (Filas 7 y 8) revisar con pruebas y capturas | Encontró «Comics» en plural sin reconocer, ids repetidos en la ficha (`id_texto`), una imagen rota y el carrusel que ensanchaba la página a 3312 px | 🔴 Errores de la IA detectados por sus pruebas y la revisión visual |
| 10 | 26 nov | Diseño | Pantalla de inicio de sesión (7 versiones) | Libreros ilustrados con los gatos de la autora, luego una versión más limpia, dos columnas y finalmente un cartel geométrico de bloques-libro con la paleta pastel y un botón con degradado | 🟡 La autora pidió cambios en cada versión hasta el cartel final ✅ |
| 11 | 26 nov | Diseño | Ficha, Compartidos y filtros más simples | Progreso con anillo, estados en pastel, una sola barra de filtros, conteo de días en Compartidos y botón «Devuelto»; «Guardar» sin ícono | 🟡 La autora quitó «Vencido hace…», la pregunta del botón y el ícono de Guardar ✅ |
| 12 | 26 nov | Funcionalidad | Librero para 200+ libros, Mi cuenta, editar compartidos y anotaciones, cámara | Carrusel de 10 libros por estante con «Ver los N libros» y arrastre; Mi cuenta con foto y tratamiento; espejo en la laptop y linterna en el celular | ✅ |
| 13 | 26 nov | Fase 2 · IA | IA generativa con n8n y un LLM gratuito | `services/ia.py` con webhooks de n8n (si n8n está apagado, la app sigue); clasificar, resumir, borrador de reseña y agente con herramientas y token que caduca; workflows generados por script | ✅ Integración verificada con n8n real y modelo simulado |
| 14 | 27 nov | QA manual | Prueba con la API key real de Gemini | `gemini-2.5-flash`, el modelo que eligió la IA, ya estaba retirado (404); `gemini-3.8-flash` respondía 503 (saturado). Se cambió a `gemini-3.5-flash` | 🔴 Dato desactualizado de la IA, detectado por la autora · ✅ «Cien años de soledad» → Novela |
| 15 | 27 nov | IA | Respuestas con asteriscos e «(ID: 25)»; quitar «Persona lectora» | Markdown seguro (escapa el HTML antes de dar formato), limpieza de ids y «compartido» en las instrucciones; solo Lectora o Lector | ✅ |
| 16 | 27 nov | IA | Que el asistente agregue libros con título y autor | Herramienta `agregar_libro`: busca el ISBN, trae los datos y no duplica | 🟡 La autora notó campos vacíos; se completan con otra edición. Una prueba detectó que sin ISBN no se buscaban los datos 🔴 |
| 17 | 27 nov | Diseño + IA | Formulario del libro: completar datos y sinopsis | Formulario en bloques; «Escribir con IA» (sinopsis); «Completar datos con IA» con título y autor, validado en Django (año, páginas, género, ISBN con dígito de control) | 🟡 La autora pidió usar la IA en vez de los catálogos, mover el botón y quitar mensajes ✅ |
| 18 | 27 nov | Diseño + IA | Inicio en el celular y acceso al agente | Tarjeta reorganizada y caja «Pregúntale a tu asistente» | ✅ |
| 19 | 1 dic | Multiagentes + MCP | La guía pide multiagentes con roles y MCP | Servidor MCP en Django (`/mcp/`, 6 herramientas, token por persona); en n8n, coordinador con memoria y 4 especialistas, cada uno con su modelo y solo las herramientas de su rol. Probado con el cliente MCP oficial y n8n real | ✅ Probado por la autora con Gemini; revisó y fusionó el PR #1 |
| 20 | 2 dic | Proceso | Backlog, historial de cambios, criterios de aceptación, skills e issues del trabajo previo | Issues #2–#6 y #9–#25 con etiquetas; `CHANGELOG.md`, `specs/acceptance-criteria.md`, `CLAUDE.md` y 3 skills | ✅ La autora fusionó el PR #8; descartó la tarea de los laboratorios y el despliegue |
| 21 | 2 dic | Documentación | Modelo de datos, autoría de los commits desde una laptop prestada, presentación fuera del repositorio y este registro más breve | `specs/data-model.md` desde `models.py`, nota de autoría, `*.pptx` en `.gitignore` y AI_LOG agrupado por pantalla con la decisión de la autora en cada fila | ⏳ Revisión del PR #26 |

## Resumen
- **21 registros** (de 50 iniciales, agrupados por tema).
- **Errores de la IA detectados y corregidos:** 4 filas (4, 9, 14 y 16). Los detectaron sus propias pruebas, la revisión visual o la prueba real de la autora.
- **Decisiones de la autora que cambiaron la propuesta de la IA:** 6 filas (6, 7, 10, 11, 16 y 17), por ejemplo conservar el degradado pese al contraste o usar la IA en lugar de los catálogos.
