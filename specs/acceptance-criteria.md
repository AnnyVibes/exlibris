# Criterios de aceptación

Cada outcome de [outcomes.md](outcomes.md) se acepta cuando se cumplen sus criterios. El formato es
**Dado / Cuando / Entonces**. La columna «Verificación» indica la prueba automática que lo cubre
(`python manage.py test`, que se ejecuta en cada push y PR en GitHub Actions) o la prueba manual.

## OC-01
**Registrar un libro en menos de 15 segundos escaneando el ISBN.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-01.1 | **Dado** un código de barras de un libro, **cuando** la cámara lo lee, **entonces** se abre el formulario con el ISBN-13 ya validado. | Manual (celular por HTTPS) · `test_libros.AltaLibroTests.test_busqueda_por_isbn_precarga_formulario` |
| AC-01.2 | **Dado** un ISBN-10 o con guiones, **cuando** se busca, **entonces** se guarda como ISBN-13. | `test_isbn` (7 pruebas), `test_libros.AltaLibroTests.test_alta_manual_normaliza_isbn` |
| AC-01.3 | **Dado** un código que no es ISBN (EAN que no empieza con 978/979), **cuando** se escanea, **entonces** se muestra un aviso y no se guarda. | `test_libros.AltaLibroTests.test_isbn_escaneado_invalido_muestra_aviso` |
| AC-01.4 | **Dado** un libro que ya tengo, **cuando** lo escaneo, **entonces** se abre su ficha en lugar de duplicarlo. | `test_libros.AltaLibroTests.test_escanear_un_libro_que_ya_tengo_lleva_a_su_ficha` |
| AC-01.5 | Escanear y guardar toma menos de 15 s. | Manual con cronómetro en la demo |

## OC-02
**Los datos del libro se completan solos.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-02.1 | **Dado** un ISBN conocido, **cuando** se busca, **entonces** se rellenan título, autor, editorial, páginas, portada y género desde Open Library y Google Books. | `test_catalogo.CatalogoTests` |
| AC-02.2 | **Dado** que el catálogo no tiene datos de ese ISBN, **cuando** se busca, **entonces** se completan con otra edición del mismo título, conservando el ISBN. | `test_catalogo.CompletarDatosTests` |
| AC-02.3 | **Dado** el título y el autor, **cuando** pulso «Completar datos con IA», **entonces** solo se rellenan los campos vacíos y nada se guarda hasta pulsar «Guardar». | `test_libros.CompletarDatosFormularioTests` |
| AC-02.4 | **Dado** que la IA devuelve un año imposible, 0 páginas o un ISBN con dígito de control incorrecto, **entonces** esos datos se descartan. | `test_libros.CompletarDatosFormularioTests.test_isbn_valido_y_datos_imposibles` |
| AC-02.5 | **Dado** que el catálogo no responde, **entonces** el libro se puede completar a mano. | `test_libros.AltaLibroTests.test_isbn_no_encontrado_permite_completar_a_mano` |

## OC-03
**Las anotaciones quedan guardadas por libro, contadas y se pueden buscar.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-03.1 | **Dado** un libro, **cuando** escribo una anotación con página, **entonces** aparece en su ficha y el contador aumenta. | `test_resenas_anotaciones…test_conteo_de_anotaciones`, `…test_anotacion_vacia` |
| AC-03.2 | **Dado** varias anotaciones, **cuando** busco una palabra en «Anotaciones», **entonces** solo aparecen las que la contienen. | `test_resenas_anotaciones…test_buscar_anotaciones` |
| AC-03.3 | **Dado** una anotación, **cuando** la edito, **entonces** se guarda el cambio y vuelvo a la página de origen; un texto vacío no se guarda. | `test_editar.EditarAnotacionTests` |
| AC-03.4 | **Dado** un libro con notas, **cuando** pulso «Resumir con IA», **entonces** se guarda un resumen por temas con fecha, y si la IA falla no se borra el anterior. | `test_ia.VistasIATests.test_resumir_guarda_y_muestra`, `…test_resumir_con_ia_apagada_no_borra_el_anterior` |

## OC-04
**Cada libro leído tiene reseña y calificación.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-04.1 | **Dado** un libro, **cuando** guardo una calificación de 1 a 5 y un texto, **entonces** queda una sola reseña que se puede editar. | `test_resenas_anotaciones…test_crear_y_editar_una_sola_resena`, `…test_calificacion_fuera_de_rango` |
| AC-04.2 | **Dado** mis anotaciones y estrellas, **cuando** pulso «Sugerir borrador con IA», **entonces** aparece un borrador sin marcas de formato que no se guarda solo. | `test_ia.VistasIATests.test_borrador_de_resena_no_guarda`, `test_ia.FormatoRespuestasTests.test_borrador_sin_marcas` |
| AC-04.3 | **Dado** libros calificados, **entonces** las estadísticas muestran la calificación media. | `test_estadisticas.EstadisticasTests.test_resumen` |

## OC-05
**Saber qué libros compartí, con quién y desde hace cuántos días.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-05.1 | **Dado** un libro, **cuando** lo comparto con una persona, **entonces** aparece en «Compartidos» con los días transcurridos y la fecha de devolución. | `test_prestamos.ConteoDiasTests`, `test_prestamos.PrestamoVistasTests` |
| AC-05.2 | **Dado** un libro ya compartido, **cuando** intento compartirlo otra vez, **entonces** se muestra un error. | `test_prestamos.PrestamoServicioTests.test_no_se_presta_dos_veces` |
| AC-05.3 | **Dado** que pasó la fecha de devolución, **entonces** el libro se marca como vencido. | `test_prestamos.PrestamoServicioTests.test_vencido`, `ConteoDiasTests.test_vencido_y_hoy` |
| AC-05.4 | **Dado** un libro devuelto, **entonces** pasa al historial con cuántos días duró. | `test_prestamos.ConteoDiasTests.test_duracion_en_historial` |

## OC-06
**La IA ahorra trabajo.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-06.1 | **Dado** el título, **cuando** pulso «Sugerir con IA», **entonces** se propone un género **de la lista** y hasta 5 etiquetas. | `test_ia.ServicioIATests.test_clasificar_normaliza_genero_y_etiquetas` |
| AC-06.2 | **Dado** una pregunta sobre compartidos, **cuando** la hago al asistente, **entonces** el coordinador delega en `agente_compartidos` y la respuesta usa datos reales, dice «compartido» y no muestra ids. | `test_ia.LimpiarIdsTests` · Manual con Gemini (PR #1) |
| AC-06.3 | **Dado** «Agrega *título* de *autor*», **entonces** `agente_catalogador` lo agrega como «Por leer» con ISBN y no duplica. | `test_mcp.MCPTests.test_agregar_libro`, `test_ia.AgregarLibroAgenteTests` · Manual (PR #1) |
| AC-06.4 | **Dado** cualquier cliente MCP, **cuando** se conecta a `/mcp/` con un token válido, **entonces** puede listar y usar las 6 herramientas; sin token, recibe 401. | `test_mcp.MCPTests` (11 pruebas) · Cliente MCP oficial |
| AC-06.5 | **Dado** el token de una persona, **entonces** ningún agente puede ver ni modificar la biblioteca de otra. | `test_mcp.MCPTests.test_cada_persona_ve_solo_su_biblioteca`, `test_ia.APIAgenteTests.test_libros_solo_de_quien_pregunta` |
| AC-06.6 | **Dado** que n8n está apagado, **entonces** la app sigue funcionando y muestra «La IA no está disponible». | `test_ia.ServicioIATests.test_n8n_apagado`, `test_ia.VistasIATests.test_ia_apagada_devuelve_503_con_mensaje` |

## OC-07
**Se usa desde el celular o la PC, sin costo.**

| ID | Criterio | Verificación |
|---|---|---|
| AC-07.1 | **Dado** un celular, **cuando** abro el enlace HTTPS del túnel, **entonces** puedo iniciar sesión, escanear y navegar con la barra inferior, sin desplazamiento horizontal. | Manual (iPhone) · capturas `docs/capturas/mov-*` |
| AC-07.2 | **Dado** que se cambian estilos, **entonces** el navegador no usa una copia vieja (los archivos estáticos llevan versión). | `test_libros.CacheEstaticosTests`, `test_libros.CacheImagenesTests` |
| AC-07.3 | Todo el software es libre o usa capas gratuitas (Django, SQLite, n8n, Gemini gratuito u Ollama, Cloudflare Tunnel, GitHub). | Revisión de `requirements.txt` y de la arquitectura |
| AC-07.4 | **Dado** cualquier página privada, **cuando** no hay sesión, **entonces** se redirige al inicio de sesión. | `test_libros.AccesoTests.test_paginas_requieren_sesion` |
