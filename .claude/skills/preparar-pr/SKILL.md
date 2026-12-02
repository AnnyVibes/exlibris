---
name: preparar-pr
description: Lista de verificación de Ex Libris antes de hacer commit y abrir un pull request (pruebas, AI_LOG, CHANGELOG, textos, capturas, rama y PR). Úsala cuando termines un cambio y vayas a subirlo.
---

# Preparar un PR en Ex Libris

1. **Rama**: no trabajes en `main`. Usa `feature/…`, `fix/…` o `docs/…` y relaciona el issue (`Closes #n`).
2. **Pruebas**: `python manage.py test` debe terminar en `OK`. Si cambiaste una regla o un acceso, agrega su prueba
   y anótala en `specs/business-rules.md` o `specs/acceptance-criteria.md`.
3. **Textos**: busca palabras prohibidas en lo que cambiaste:
   ```bash
   grep -rinE ">[^<{]*\b(prestad[oa]s?|préstamos?|persona lectora|guardar cambios)\b" biblioteca/templates
   ```
   Debe salir vacío (solo revisa el texto visible, no nombres de código como `prestado_el`) (en la interfaz se dice «compartido», «Lectora/Lector» y «Guardar»).
4. **Interfaz**: si tocaste plantillas o CSS, revisa con capturas a 390 px y 1440 px que no haya desplazamiento horizontal.
5. **Generados**: si cambiaste prompts o nodos, ejecuta `python n8n/generar_workflows.py`; si cambió la arquitectura,
   `python docs/entrega-arquitectura/generar_diagrama.py`.
6. **Documentación**:
   - `AI_LOG.md`: nueva fila (fecha, fase, herramienta, pedido, lo que hizo la IA y la revisión humana; estado ✅ / ⏳ / 🔴).
   - `CHANGELOG.md`: entrada en «Sin publicar» (Agregado / Cambiado / Corregido).
7. **Secretos**: `git diff --cached` no debe contener API keys, `db.sqlite3`, `media/` ni capturas sueltas en la raíz.
8. **Commit** con mensaje en español que diga qué y por qué; termina con `Co-Authored-By: Claude …`.
9. **PR** hacia `main`: qué cambia, cómo se probó (casillas) y qué debe revisar la persona. No fusiones: la revisión
   y la fusión las hace la persona responsable.
