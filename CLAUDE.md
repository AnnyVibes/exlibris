# Ex Libris · instrucciones para el agente de desarrollo

Biblioteca personal con IA (proyecto final de Tópicos Especiales II, UTP). La persona responsable decide; el agente
propone, implementa y documenta. Todo en **español**.

## Antes de cambiar algo
- Lee la spec que aplica en `specs/` (outcomes, requisitos, reglas de negocio, arquitectura, api, criterios de aceptación).
- Si un cambio contradice una regla de `specs/business-rules.md`, pregunta antes.

## Stack y comandos
- Django 5.2 + SQLite, Python 3.12+. CSS propio en `biblioteca/static/biblioteca/css/exlibris.css` (sin framework).
- IA: n8n (Docker) + Gemini `models/gemini-3.5-flash` u Ollama. Multiagente y servidor MCP: ver `n8n/README.md`.
- Pruebas: `python manage.py test` (deben pasar todas antes de cada commit). CI: `.github/workflows/tests.yml`.
- Workflows de n8n: **nunca** edites los JSON a mano; cambia `n8n/generar_workflows.py` y ejecútalo.
- Diagrama: cambia `docs/entrega-arquitectura/generar_diagrama.py` y ejecútalo.
- Comandos para la persona usuaria (Windows/PowerShell): `COMANDOS.md`.

## Código
- La lógica va en `biblioteca/services/`; las vistas solo orquestan. Las herramientas de los agentes están en
  `services/herramientas.py` y las comparten `/mcp/` y `/api/ia/`.
- Toda consulta se filtra por la persona (`propietario`): nadie ve datos ajenos. Cada cambio de acceso lleva su prueba.
- Las respuestas de la IA se validan en Django (género de la lista, ISBN con dígito de control, rangos) y la IA
  **solo sugiere**: nada se guarda sin que la persona pulse «Guardar».
- Archivos estáticos con la etiqueta `{% estatico %}` (versión en la URL para evitar caché vieja).

## Textos y diseño (decisiones de la persona responsable)
- Los préstamos se llaman **«compartidos»**; nunca «préstamo» ni «prestado» en la interfaz ni en la IA.
- Tratamiento: solo «Lectora» o «Lector».
- Botones de guardar: solo el texto **«Guardar»**, sin ícono.
- Paleta pastel lila, rosa y amarillo; el degradado arcoíris (`--degradado-arcoiris`) en Escanear, Buscar, Iniciar
  sesión y Crear cuenta. Tipografía del sistema.
- La IA nunca muestra ids internos ni inventa datos.
- Revisa los cambios de interfaz en celular (390 px) y escritorio (1440 px) sin desplazamiento horizontal.

## Proceso (lo pide la guía del proyecto)
- Trabaja en una **rama** (`feature/…`, `fix/…`, `docs/…`) y abre un **PR** hacia `main` con «Closes #n» del issue.
  La revisión y la fusión las hace la persona responsable.
- Cada commit del agente termina con `Co-Authored-By: Claude …`.
- Actualiza `AI_LOG.md` (una fila por pedido: qué se pidió, qué hizo la IA, qué revisó o corrigió la persona) y
  `CHANGELOG.md` (sección «Sin publicar»).
- Nunca subas secretos: la API key de Gemini vive solo en las credenciales de n8n. No subas `db.sqlite3`, `media/` ni capturas sueltas.

## Skills del proyecto (`.claude/skills/`)
- `preparar-pr`: lista de verificación antes de abrir un PR.
- `workflows-n8n`: cambiar y regenerar los workflows, y cómo reimportarlos.
- `probar-mcp`: probar el servidor MCP y el multiagente.
