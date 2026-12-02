# Modelo de datos

Base de datos SQLite manejada con el ORM de Django (`biblioteca/models.py`). Todas las tablas de la biblioteca
cuelgan de una persona usuaria (`User` de Django), así cada consulta se filtra por su dueña o dueño.

```
                       ┌── 0..1 Perfil              (foto, tratamiento)
User ──────────────────┼── 0..1 PreferenciaLibrero  (color y estilo del librero)
  │ propietario        │
  └── 1 ── * Libro ────┼── 0..1 Resena              (calificación y texto)
                       ├── 1..* Anotacion           (ideas por página)
                       └── 0..* Prestamo            («compartido»: con quién y hasta cuándo)
```

## Entidades

### Libro
| Campo | Tipo | Notas |
|---|---|---|
| propietario | FK → User | dueña o dueño del libro; se borra en cascada |
| isbn | texto (13) | ISBN-13 validado; opcional (BR-01) |
| titulo | texto (255) | obligatorio |
| autores, editorial | texto (255) | opcionales |
| anio, paginas | entero positivo | opcionales |
| portada | imagen | subida por la persona (JPG, PNG o WEBP, hasta 5 MB, reducida a 900 px) |
| portada_url | URL (500) | enlace de la portada del catálogo; la imagen subida tiene prioridad |
| descripcion | texto largo | sinopsis (del catálogo, escrita a mano o con IA) |
| genero | texto (80) | uno de los 29 géneros de `services/generos.py` (BR-09) |
| estado | opción | `por_leer` (por defecto), `leyendo`, `leido` |
| pagina_actual | entero positivo | progreso; no supera `paginas` (BR-05) |
| resumen_ia | texto largo | resumen de las anotaciones hecho por la IA |
| resumen_ia_fecha | fecha y hora | cuándo se generó el resumen |
| creado, actualizado | fecha y hora | automáticos |

Propiedades calculadas (no se guardan): `progreso` (%), `imagen_portada` (subida o enlace) y `prestamo_activo`.

### Resena
| Campo | Tipo | Notas |
|---|---|---|
| libro | 1 a 1 → Libro | una sola reseña por libro (BR-06) |
| calificacion | entero | de 1 a 5 |
| texto | texto largo | opcional; el borrador con IA no se guarda solo |
| actualizado | fecha y hora | automático |

### Anotacion
| Campo | Tipo | Notas |
|---|---|---|
| libro | FK → Libro | se cuentan por libro |
| pagina | entero positivo | opcional |
| texto | texto largo | obligatorio |
| creado | fecha y hora | automático |

### Prestamo (en la interfaz: «compartido»)
| Campo | Tipo | Notas |
|---|---|---|
| libro | FK → Libro | |
| persona | texto (120) | con quién se compartió; obligatorio |
| contacto | texto (120) | opcional |
| prestado_el | fecha | «compartido el», por defecto hoy |
| devolver_el | fecha | fecha acordada de devolución; no puede estar en el pasado al compartir (BR-04) |
| devuelto_el | fecha | vacía mientras el libro no vuelve |
| notas | texto (255) | opcional |

Propiedades calculadas: `dias` (días compartido o duración), `dias_para_devolver` y `vencido`.

### PreferenciaLibrero
| Campo | Tipo | Notas |
|---|---|---|
| usuario | 1 a 1 → User | una por persona |
| color | opción | `lila` (por defecto), `rosa`, `celeste`, `menta`, `madera`, `noche` |
| estilo | opción | `mueble` (por defecto) o `repisas` |

### Perfil
| Campo | Tipo | Notas |
|---|---|---|
| usuario | 1 a 1 → User | se crea al registrarse |
| foto | imagen | recortada en cuadrado a 400 px |
| tratamiento | opción | `lectora` (por defecto) o `lector` |

El nombre, el correo y la contraseña están en el `User` de Django.

## Restricciones en la base de datos
| Nombre | Regla |
|---|---|
| `isbn_unico_por_usuario` | (propietario, isbn) es único cuando el ISBN no está vacío: el mismo libro no se repite en una biblioteca, pero sí en la de otra persona (BR-02) |
| `un_prestamo_activo_por_libro` | un libro tiene como máximo un compartido sin devolver (BR-03) |

## Datos que no se guardan
- El **token de los agentes** de IA no se guarda: es una firma con el id de la persona y su duración (`django.core.signing`).
- La **API key de Gemini** vive solo en las credenciales de n8n.
- La **memoria del asistente** (los últimos 10 intercambios de cada conversación) la guarda n8n, no Django.

## Historia de las migraciones
| Migración | Cambio |
|---|---|
| 0001 | Modelo inicial: Libro, Resena, Anotacion, Prestamo |
| 0002 | Portada subida y género de lista cerrada |
| 0003 | Se quita el estado «Abandonado» (pasan a «Por leer») |
| 0004 | PreferenciaLibrero |
| 0005 | Textos de «compartido» en los campos |
| 0006 | Perfil (foto y tratamiento) |
| 0007 | Resumen de IA y su fecha |
| 0008 | Se quita «Persona lectora» (pasan a «Lectora») |
