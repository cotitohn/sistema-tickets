# Sistema de tickets IT — documentación para técnicos y para armar la presentación

Este documento describe el sistema tal como está al cierre de la fase 9 (imágenes en el servidor, visor a pantalla completa y el rastro del encabezado según la pantalla). Sirve para dos lectores:

1. Los técnicos que van a operar el soporte.
2. Un agente que va a convertir este texto en una presentación visual. La sección siguiente es el encargo para ese agente. El resto es la fuente. Si un dato no está aquí, no está en el producto: no lo inventes.

Fecha de esta redacción: 30 de noviembre de 2026.

## Encargo para el agente de la presentación

Público: los técnicos de TI que van a usar el panel. Son pocas personas (el diseño cabe en unos 3 técnicos y el resto de la oficina son clientes, unas 50 cuentas en total). Habla en español, en segunda persona de trabajo (“ustedes cierran el ticket”), sin jerga de framework salvo en una diapositiva de arquitectura.

Estética sugerida, alineada con el producto: fondo azul noche, tarjetas de vidrio, acento cian y azul eléctrico, logo “Nexus IT”. No hace falta capturar pantallas si no las tienes; describe la pantalla y deja un recuadro para pegar una captura después.

No pongas en ninguna diapositiva:

- Porcentajes, tendencias, “+12 %”, badges de notificación ni gráficos inventados. El panel solo muestra conteos reales por estado.
- Roles distintos de `tecnico` y `cliente`.
- Registro público, recuperación de contraseña por correo, chat en vivo, aplicación móvil nativa, ni un historial visible. El historial se guarda en la base y todavía no tiene pantalla ni endpoint. El único correo del sistema es el de una solicitud de aprobación, y solo sale si SMTP está configurado. Las imágenes sí se pueden adjuntar: JPEG, PNG o WebP, en el ticket o en un comentario.
- La promesa de que Netlify reemplaza al servidor. `netlify.toml` solo construye el frontend estático. La API y la base viven en el servidor propio, bajo el mismo dominio. Separar el sitio rompe las cookies.

Propuesta de 16 diapositivas. Cada una indica qué hecho usar, no el texto final.

| # | Título | Qué debe decir, y nada más |
|---|---|---|
| 1 | Soporte IT en un solo panel | Sistema interno. Un sitio, una API, una base. Los clientes abren tickets; los técnicos los atienden. |
| 2 | Quién entra y quién no | Dos roles. No hay auto-registro. El primer técnico se crea por comando. Las cuentas nuevas cambian la contraseña al primer ingreso. |
| 3 | Cómo está armado | Internet → Caddy (80/443) → `/api` al backend y el resto al frontend. PostgreSQL no se publica a internet. En la máquina del servidor escucha solo en `127.0.0.1:5432`. |
| 4 | Un día de un cliente | Entra, ve sus tickets, crea uno, comenta. No cambia estado ni asignación. Un ticket ajeno no existe para él (404), salvo que lo hayan elegido para aprobarlo: ese sí lo ve y puede aprobarlo. |
| 5 | Un día de un técnico | Ve todos, filtra, se asigna trabajo, cambia estado, comenta, crea usuarios y puede desactivarlos. En un ticket abierto puede pedir aprobación. |
| 6 | La vida de un ticket | `abierto` puede ir a trabajo o pedir aprobación. `pendiente_aprobacion` solo lo suelta quien fue elegido, y queda `aprobado`. Después el técnico lo pasa a `en_progreso`. `cerrado` no vuelve. |
| 7 | El panel | Seis conteos reales: abiertos, por aprobar, aprobados, en progreso, esperando cliente y cerrados. Cola de los 5 más recientes. “Mis tareas” son los asignados a ese técnico, hasta 4. |
| 8 | Prioridad y búsqueda | Prioridades `baja`, `media`, `alta`, `urgente`. La búsqueda mira solo el título. |
| 9 | Comentarios, imágenes y asignación | Se puede comentar aunque esté cerrado. Una imagen del ticket o del comentario se abre en grande, con acercar y alejar. Asignar solo a un técnico activo, o quitar la asignación. |
| 10 | Seguridad en una frase | Contraseña con Argon2, sesión en cookie HttpOnly de 60 minutos, CSRF en cada cambio, bloqueo tras intentos fallidos. El navegador no guarda el token en `localStorage`. |
| 11 | Qué queda anotado | Cada alta, cada cambio de estado, cada solicitud de aprobación, cada aprobación y cada cambio real de asignación deja un evento. Todavía no se consulta desde la pantalla. |
| 12 | El celular | El menú ocupa la pantalla. La cola se ve en tarjetas. En escritorio sigue la tabla. |
| 13 | Cómo se publica | Un servidor con Docker. Hacia internet solo se abren 80 y 443. El dominio va en `SITE_ADDRESS`. `COOKIE_SECURE=true` cuando hay HTTPS. La base queda en `127.0.0.1:5432` de ese servidor. |
| 14 | Cada noche hay una copia | `pg_dump` a las 02:15, 14 días, y una carpeta fuera de ese disco. Restaurar exige `RESTORE_CONFIRM=si` y detiene el sitio un momento. |
| 15 | Qué se probó | Fase 6: 46 de backend y 4 de frontend, en verde, y esa suite no se relanzó en la fase 7. Fase 8: 50 de backend (esas 46 más 4 de aprobación), relanzadas en verde. Fase 9: 56 de backend, relanzadas en verde. Las 4 de frontend no se volvieron a lanzar. |
| 16 | Qué no hace todavía | Sin historial en pantalla, sin borrar tickets, sin editar el texto original de un ticket. Las imágenes son JPEG, PNG o WebP y viven en un volumen del servidor; la copia de la base no las incluye. El correo solo avisa una solicitud de aprobación, y solo si SMTP está configurado. |

## 1. Para qué existe

Es el sistema interno de tickets de soporte de TI de la organización. No es un producto público. Lo usan unas 50 personas: alrededor de 3 técnicos y el resto clientes.

Un cliente describe un problema. Un técnico lo toma, lo mueve de estado, lo comenta y lo cierra. Si el caso lo exige, antes de trabajarlo pide aprobación a una persona que ya tiene cuenta. La oficina no se registra sola: un técnico crea cada cuenta.

Nombre visible del producto: **Nexus IT · Soporte**.

## 2. Arquitectura

Es un monolito modular. Una API, un frontend, una base PostgreSQL. No hay microservicios, colas, Redis, GraphQL, WebSockets ni Kubernetes.

```
Internet
   │
   ▼
Caddy  (hacia internet solo 80 y 443, HTTPS automático con el dominio)
   ├── /api/*  →  backend FastAPI, red "edge"  →  PostgreSQL 16, red "data"
   │                                              el host solo lo ve en 127.0.0.1:5432
   └── /*      →  archivos estáticos de React
                  no abren conexión con la base
```

El navegador habla con un solo dominio. Por eso no hay CORS: el frontend y la API comparten origen y la cookie de sesión viaja sola. Montar el frontend en otro dominio (incluido el Netlify que solo construye estáticos) deja la API fuera de alcance. El camino de producción previsto es Docker en el servidor propio.

Capas del backend, en este orden y sin saltárselo: **router → service → repository → modelo**. El router no contiene reglas de negocio ni SQL. El frontend no es la barrera de seguridad: ocultar un botón es solo comodidad; la API vuelve a comprobar el rol y el dueño del ticket.

Redes de Docker:

| Red | Quién está | Para qué |
|---|---|---|
| `edge` | Caddy, backend, y el contenedor que construye el frontend | Publicar el sitio y proxy de la API |
| `data` | backend y `db` | Que solo el backend hable con PostgreSQL |

Volúmenes:

| Volumen | Contenido |
|---|---|
| `pgdata` | Datos de PostgreSQL |
| `frontend_dist` | Build de React que Caddy sirve en `/srv` |
| `caddy_data` | Certificados |
| `caddy_config` | Configuración interna de Caddy |
| `adjuntos` | Imágenes de tickets y comentarios. Solo lo monta el backend, en `/data/adjuntos`. Caddy no lo ve |

El contenedor `frontend` no se queda encendido: instala, compila y copia `dist` al volumen. Luego termina. Caddy espera a que ese trabajo acabe y a que el backend responda en `/api/health`.

Usuarios de sistema dentro de los contenedores: el backend arranca como root el tiempo justo para crear `/data/adjuntos` y dejarla de `appuser` (uid 10001); el proceso que atiende sigue como `appuser`. PostgreSQL y Caddy usan el usuario de sus imágenes oficiales. El contenedor del frontend es root solo mientras compila y luego se apaga.

Arranque del backend: `alembic upgrade head` y después Gunicorn con 2 workers Uvicorn, escuchando en `0.0.0.0:8000` dentro de la red de Docker. Si el proceso que arranca es `pytest`, `ruff` o `black`, no migra: así las pruebas no alteran el arranque.

## 3. Versiones fijadas

No se cambian sin una decisión explícita.

| Pieza | Versión |
|---|---|
| Python | 3.12.12 (imagen `python:3.12.12-slim-bookworm`) |
| FastAPI | 0.165.0 |
| python-multipart | 0.0.34. Solo para recibir el formulario de una imagen |
| Pydantic | 2.14.4 |
| pydantic-settings | 2.16.3 |
| SQLAlchemy | 2.1.9, estilo 2.0 (`select()`) |
| Alembic | 1.20.1 |
| psycopg | 3.3.9 |
| PyJWT | 2.15.1, algoritmo HS256 |
| argon2-cffi | 25.1.0 (Argon2id, parámetros por defecto de la librería) |
| Uvicorn | 0.55.0 |
| Gunicorn | 27.0.1 |
| PostgreSQL | 16.11 (`postgres:16.11-bookworm`) |
| Caddy | 2.10.2 |
| Node (solo para construir) | 24.11.1 |
| React | 19.3.1 |
| TypeScript | 6.0.3, modo estricto. No es 7: `typescript-eslint` 8.74.0 exige TypeScript anterior a 6.1 |
| Vite | 8.4.0 |
| React Router | 8.5.3 (paquete `react-router`, no `react-router-dom`) |
| TanStack Query | 5.108.4 |
| Tailwind CSS | 4.3.5 |
| Vitest | 5.1.2 |
| pytest | 9.2.0 |
| httpx | 0.29.0 |
| ruff | 0.17.6 |
| black | 26.10.1 |

No hay `package-lock.json`. La imagen hace `npm install` con esas versiones exactas.

## 4. Roles y reglas que no se negocian

Solo existen dos roles: `tecnico` y `cliente`.

| Acción | Cliente | Técnico |
|---|---|---|
| Crear ticket | Sí | Sí |
| Ver el listado | Los que él creó y aquellos en los que es quien aprueba | Todos |
| Abrir un ticket por id | Si él lo creó o si es quien aprueba; si no, 404 | Cualquiera que exista; si no existe, 404 |
| Ver el estado | El de esos tickets | El de todos |
| Comentar | En los que puede abrir, también si están cerrados | En todos, también cerrados |
| Ver, subir y descargar imágenes | En los tickets que puede abrir, también cerrados | En todos |
| Pedir aprobación | No (403) | Sí, si el ticket está abierto |
| Aprobar | Solo si el técnico lo eligió a él y el ticket está pendiente | Igual: solo si es la persona elegida |
| Cambiar estado o cerrar | No (403) | Sí, si la transición es válida |
| Asignar o quitar asignación | No (403) | Sí |
| Crear, listar o modificar usuarios | No (403) | Sí |
| Desactivar o degradar al último técnico activo | No aplica | No (409) |
| Registrarse solo | No existe esa pantalla ni ese endpoint | Igual |

El filtro del cliente no es un `if` en el router. La consulta lleva `creado_por = usuario actual` o `aprobador_id = usuario actual`. Por eso un id ajeno responde **404 “Ticket no encontrado”** y no 403: un 403 revelaría que el ticket existe. La excepción de quien aprueba no abre el resto de los tickets.

Ocultar “Usuarios”, “Mis asignados” y “Sin asignar” a un cliente es solo la interfaz. Si llama la API igual, recibe 403.

No se borra un usuario ni un ticket. Un técnico desactiva la cuenta (`activo: false`). Un usuario inactivo no inicia sesión y no puede quedar como asignado.

El técnico creado por el comando de consola no está obligado a cambiar la contraseña. Toda cuenta creada desde la API o desde la pantalla Usuarios nace con `debe_cambiar_password: true` y no puede hacer otra cosa hasta cambiarla.

## 5. Flujos de uso

### 5.1 Primer arranque

1. Se copia `.env.example` a `.env` y se cambian la contraseña de PostgreSQL, `DATABASE_URL` y `JWT_SECRET` (mínimo 32 caracteres).
2. `docker compose up -d --build`.
3. Caddy responde en el dominio. `/api/health` devuelve `{"status":"ok"}` si la base acepta `SELECT 1`.
4. Se crea el primer técnico. Esa persona entra en `/ingresar`.
5. Desde Usuarios crea al resto. Cada uno, al entrar, cae en `/contrasena` hasta elegir una clave nueva de al menos 12 caracteres, distinta de la temporal.

Comando del primer técnico, con el stack ya en marcha:

```powershell
docker compose run --rm backend python -m app.cli create-tecnico --nombre "Ada Lovelace" --email ada@example.com --password "clave-segura-12"
```

El correo se guarda en minúsculas. Si el correo ya existe, el comando escribe “Ese correo ya está registrado” y sale con código 1. Si el nombre, el correo o la clave no pasan la validación, escribe “Datos inválidos”.

### 5.2 Entrar

1. La pantalla pide `GET /api/v1/auth/csrf`. La respuesta trae `csrf_token` y deja la cookie `csrf_token` (no es HttpOnly, SameSite=Lax).
2. El formulario envía `POST /api/v1/auth/login` con `{"email","password"}` y la cabecera `X-CSRF-Token`. El navegador manda las cookies (`credentials: include`).
3. Si la clave es correcta y la cuenta está activa, el servidor pone la cookie `access_token` (HttpOnly, SameSite=Lax, 60 minutos) y responde el usuario, sin el hash de la contraseña.
4. Si `debe_cambiar_password` es verdadero, la interfaz solo deja usar `/contrasena`. El resto de la API, salvo la propia sesión y el cambio de clave, responde 403 “Debes cambiar tu contraseña”.
5. Al guardar la clave nueva, ese indicador pasa a falso y se abre el panel.
6. Cerrar sesión hace `POST /api/v1/auth/logout`, borra `access_token` y vuelve a `/ingresar`.
7. A los 60 minutos el JWT caduca. La siguiente consulta a `/api/v1/auth/me` da 401 y la interfaz trata a la persona como si hubiera salido. No hay token de refresco: vuelve a entrar.

Mensajes de login, a propósito genéricos:

| Situación | HTTP | Cuerpo |
|---|---|---|
| Correo desconocido, clave mala, cuenta inactiva, o el correo ya está bloqueado | 401 | `{"detail":"Credenciales inválidas"}` |
| La dirección IP superó el tope | 429 | `{"detail":"Demasiados intentos. Intenta más tarde."}` |
| Falta o no coincide el CSRF | 403 | `{"detail":"CSRF token inválido"}` |

El bloqueo vive en la tabla `login_attempts`, no en Redis. Cinco fallos del mismo correo en 15 minutos lo bloquean 15 minutos. El tope por IP es 30 fallos en la misma ventana, también 15 minutos de bloqueo, para no cerrar la oficina entera por una sola salida a internet. Un acierto borra el contador de ese correo. La IP se toma del primer valor de `X-Forwarded-For` si viene esa cabecera; si no, de la conexión directa.

### 5.3 Un cliente

1. Ve el panel con el subtítulo “Así van las solicitudes que abriste” y seis conteos. Esas cifras suman los tickets que creó y aquellos en los que es quien aprueba.
2. La cola muestra sus tickets, no los de otros.
3. En lugar de “Mis tareas” lee un texto: puede comentar para dar detalle; el estado y la asignación los cambia un técnico.
4. En “Mis tickets” lista, filtra y busca solo lo suyo.
5. “Nuevo ticket” pide título, descripción, categoría y prioridad. Nace en `abierto`, sin asignar.
6. En el detalle ve datos, descripción y comentarios. No ve los formularios de estado, de asignación ni de pedir aprobación.
7. Si el técnico lo eligió para aprobar, en ese ticket ve el título y la descripción de la solicitud y el botón “Aprobar ticket”. No puede cambiar el estado de trabajo.
8. Puede publicar un comentario de hasta 4000 caracteres, también con el ticket cerrado, en cualquier ticket que pueda abrir.
9. Puede adjuntar JPEG, PNG o WebP al crear el ticket, en el detalle y en un comentario. Al pulsar la miniatura se abre a pantalla completa, con acercar y alejar.

### 5.4 Un técnico

1. El panel dice “Resumen operativo del servicio de TI”. Los seis conteos son de todos los tickets. “Cerrados” es el total histórico de cerrados, no “los de hoy”. “Por aprobar” y “Aprobados” cuentan esos dos estados.
2. La cola son los 5 tickets más recientes de toda la oficina.
3. “Mis tareas” son hasta 4 tickets con `asignado_a` igual a su id, con prioridad, estado y tiempo relativo.
4. El menú añade “Todos los tickets”, “Mis asignados”, “Sin asignar” y “Usuarios”.
5. La búsqueda del encabezado lleva a `/tickets?q=...` y busca en el título.
6. En el detalle cambia el estado (botón “Guardar estado”) y la asignación (botón “Guardar asignación”). Puede elegir “Sin asignar”.
7. Con el ticket en `abierto` ve “Pedir aprobación”: un campo de texto, un título y una descripción. El título y la descripción ya vienen escritos (“El ticket #N necesita aprobación…”). Al escribir un nombre o un correo, la lista se reduce a los usuarios activos que coinciden y cada opción muestra `Nombre · correo`. Hay que elegir una fila; el texto suelto no cuenta como persona.
8. Comenta en cualquier ticket.
9. En Usuarios crea cuentas (cliente o técnico) y puede cambiar nombre, rol y activo. El botón de desactivar queda inutilizado si esa persona es el único técnico activo, porque la API también lo rechazaría. Quien esté activo, sea cliente o técnico, puede aparecer en el campo de quien aprueba. Un usuario inactivo no aparece y la API lo rechaza.
10. Adjunta imágenes en cualquier ticket y en sus comentarios, y las abre en grande igual que un cliente.

### 5.5 Estados

Valor inicial: `abierto`. Solo un técnico ejecuta el cambio, con `PATCH /api/v1/tickets/{id}` y cuerpo `{"estado":"..."}`.

| Desde | Puede pasar a |
|---|---|
| `abierto` | `en_progreso`, `cerrado`, o una solicitud de aprobación que lo deja en `pendiente_aprobacion` |
| `pendiente_aprobacion` | `aprobado`, y solo lo hace la persona elegida para aprobar |
| `aprobado` | `en_progreso`, `cerrado` |
| `en_progreso` | `esperando_cliente`, `cerrado` |
| `esperando_cliente` | `en_progreso`, `cerrado` |
| `cerrado` | ninguna |

La aprobación no es obligatoria. El técnico, con el ticket abierto, elige a cualquier usuario activo, un título (1–200) y una descripción (1–4000). Esos dos textos vienen rellenos con “El ticket #N necesita aprobación…” y la indicación de ver el detalle en el apartado Detalle del ticket. El campo de la persona es un texto: filtra por nombre o por correo, sin distinguir mayúsculas ni acentos, y la lista son las cuentas activas ya creadas. `POST /api/v1/tickets/{id}/aprobacion` guarda eso, pasa el ticket a `pendiente_aprobacion` e intenta enviar el título y la descripción por correo a esa persona y a quien abrió el ticket. Si `PUBLIC_BASE_URL` tiene valor, el cuerpo añade el enlace `/tickets/{id}`. Si no hay SMTP configurado, la solicitud igual queda en el panel y la respuesta trae `correo_enviado: false`. Esa persona ve el ticket aunque no lo haya creado, también después de aprobar. `POST /api/v1/tickets/{id}/aprobar` lo pasa a `aprobado`. Hasta entonces el técnico no puede ponerlo en progreso. Un cliente que no es el creador ni quien aprueba sigue recibiendo 404. No hay un botón para rechazar la solicitud.

Cualquier otro salto responde 409 “Transición de estado no permitida”. Eso incluye mandar el mismo estado, por ejemplo `en_progreso` cuando el ticket ya está `en_progreso`: la fila no cambia y no se escribe evento. No se puede reabrir. Al entrar en `cerrado` se guarda `closed_at` en UTC. La pantalla ni siquiera llama a la API si el estado elegido es el actual.

Cada alta deja un evento `tipo = "creado"` con `detalle` nulo. Cada cambio de estado deja `tipo = "cambio_estado"` y `detalle` con la forma `abierto → en_progreso`. Pedir aprobación deja `tipo = "solicitud_aprobacion"` y `detalle` con el id de quien aprueba. Aprobar deja `tipo = "aprobado"` y `detalle` nulo. No hay `GET` de esos eventos ni una pantalla de historial.

### 5.6 Asignación

`PATCH /api/v1/tickets/{id}/asignacion` con `{"asignado_a": 3}` o `{"asignado_a": null}`.

| Destino | Resultado |
|---|---|
| Técnico activo | Queda asignado |
| `null` | Queda sin asignar |
| El mismo valor que ya tenía | 200 y no se escribe evento |
| Cliente, o técnico inactivo | 409 “Solo se puede asignar a un técnico activo” |
| Id que no existe | 404 “Usuario no encontrado” |
| Ticket que no existe | 404 “Ticket no encontrado” |
| Quien llama no es técnico | 403 “No autorizado” |

El evento `asignacion` solo se escribe si el valor cambia. La primera asignación guarda el id en `detalle`. Un cambio guarda `1 → 4`. Quitar la asignación guarda `sin asignar`, o `4 → sin asignar` si antes había alguien.

### 5.7 Pantallas

| Ruta | Quién | Qué es |
|---|---|---|
| `/ingresar` | Público | Correo y contraseña. También muestra si el sistema está en línea (`/api/health`). |
| `/contrasena` | Sesión con clave temporal | Clave actual, clave nueva, confirmación. |
| `/` | Sesión lista | Panel. |
| `/tickets` | Sesión lista | Listado. Para un cliente el menú lo llama “Mis tickets”. |
| `/tickets/nuevo` | Sesión lista | Alta. |
| `/tickets/:id` | Sesión lista. Un cliente entra si lo creó o si es quien aprueba | Detalle y comentarios. Si es técnico: estado, asignación y, en `abierto`, pedir aprobación. Si es la persona elegida y está pendiente: “Aprobar ticket”. |
| `/asignados` | Técnico | Tickets con su id en `asignado_a`. |
| `/sin-asignar` | Técnico | Tickets con asignado nulo. |
| `/usuarios` | Técnico | Alta y activación. |
| Cualquier otra | — | Vuelve a `/`. |

Encima del título “Panel de soporte”, el rastro dice “Soporte / ” y el nombre de la pantalla actual. En el panel es “Panel principal”. En el listado es “Todos los tickets”, o “Mis tickets” si quien entra es cliente. También cambia a “Mis asignados”, “Sin asignar”, “Usuarios”, “Nuevo ticket” y “Detalle del ticket”.

El listado de la interfaz pide 8 tickets por página (`limit` 8, `offset` de la página). Filtros en la URL: `q`, `estado`, `prioridad`, `page`. En el celular, por debajo del ancho `md`, la tabla ancha se sustituye por tarjetas. El menú lateral, abierto en el celular, ocupa el ancho y esconde el resto hasta que se cierra.

Los desplegables (prioridad, estado, técnico, rol) no usan el menú gris del sistema operativo: son una lista de vidrio dibujada encima del resto, para que la tarjeta de comentarios no la tape. El de quien aprueba es la misma lista, con un campo de texto encima que la filtra mientras se escribe.

## 6. Modelo de datos

Seis tablas. Tres tipos enumerados de PostgreSQL: `rol_usuario`, `estado_ticket`, `prioridad_ticket`.

No se crea el esquema con `create_all` fuera de pruebas. Hay cuatro migraciones Alembic, las cuatro con `upgrade` y `downgrade`:

| Revisión | Qué hace |
|---|---|
| `611de12d152e` | Usuarios, tickets, comentarios, eventos y los tres enums |
| `c4e8a1b92d07` | `login_attempts` |
| `b7c1e0a94f22` | Estados `pendiente_aprobacion` y `aprobado`, y las columnas de la solicitud |
| `e3a9c4d17b58` | `ticket_attachments` |

### 6.1 `users`

| Columna | Tipo | Regla |
|---|---|---|
| `id` | entero identity, PK | |
| `nombre` | varchar(120) | Obligatorio, sin quedar en blanco |
| `email` | varchar(254), único | Siempre minúsculas. La base rechaza otro formato con el check `email_lowercase` |
| `password_hash` | varchar(255) | Argon2. Nunca sale en una respuesta |
| `rol` | enum `tecnico` \| `cliente` | |
| `activo` | boolean, default true | |
| `debe_cambiar_password` | boolean, default true | Falso solo en el técnico de consola, y tras un cambio exitoso |
| `created_at` | timestamptz, default now() | |

Las claves foráneas que apuntan a `users` usan `ON DELETE RESTRICT`: no se puede borrar una persona que haya creado, recibido, comentado, registrado un evento o subido una imagen.

### 6.2 `tickets`

| Columna | Tipo | Regla |
|---|---|---|
| `id` | entero identity, PK | |
| `titulo` | varchar(200) | |
| `descripcion` | text | Hasta 8000 caracteres en la API |
| `estado` | enum, default `abierto` | Índice |
| `prioridad` | enum `baja` \| `media` \| `alta` \| `urgente` | |
| `categoria` | varchar(80) | Texto libre, no es un enum |
| `creado_por` | FK `users.id` | Índice. Quién lo abrió |
| `asignado_a` | FK `users.id`, nulo | Índice |
| `aprobador_id` | FK `users.id`, nulo | Índice `ix_tickets_aprobador_id`. Quién debe aprobar. Se conserva después de aprobar para que siga viendo el ticket |
| `aprobacion_titulo` | varchar(200), nulo | Título del aviso |
| `aprobacion_descripcion` | text, nulo | Hasta 4000 caracteres en la API |
| `created_at` | timestamptz | |
| `updated_at` | timestamptz | Se actualiza al modificar la fila |
| `closed_at` | timestamptz, nulo | Solo cuando el estado pasa a `cerrado` |

Orden del listado: `created_at` descendente y, a igualdad, `id` descendente.

### 6.3 `ticket_comments`

| Columna | Tipo | Regla |
|---|---|---|
| `id` | entero identity, PK | |
| `ticket_id` | FK `tickets.id`, `ON DELETE RESTRICT` | Índice. Un `DELETE` del ticket lo rechaza la base mientras exista este comentario |
| `autor_id` | FK `users.id`, `ON DELETE RESTRICT` | |
| `mensaje` | text | Hasta 4000 caracteres en la API |
| `created_at` | timestamptz | |

Orden de lectura: `created_at` ascendente e `id` ascendente. El comentario no se copia a `ticket_events`.

No hay endpoint para borrar un ticket. Si alguien borrara la fila en SQL, PostgreSQL no arrastra comentarios, eventos ni imágenes: las claves `ticket_id` son `ON DELETE RESTRICT`, así que el `DELETE` falla mientras quede uno. Tampoco se borran solos.

### 6.4 `ticket_events`

| Columna | Tipo | Regla |
|---|---|---|
| `id` | entero identity, PK | |
| `ticket_id` | FK `tickets.id`, `ON DELETE RESTRICT` | Índice. Igual que los comentarios: impide borrar el ticket mientras exista el evento |
| `actor_id` | FK `users.id`, `ON DELETE RESTRICT` | Quién hizo la acción |
| `tipo` | varchar(50) | Texto, no enum. Hoy se usa `creado`, `cambio_estado`, `asignacion`, `solicitud_aprobacion`, `aprobado` |
| `detalle` | text, nulo | Puede ir vacío |
| `created_at` | timestamptz | |

No hay endpoint de lectura. Existe para una fase futura, no para la presentación actual.

### 6.5 `login_attempts`

| Columna | Tipo | Regla |
|---|---|---|
| `subject` | varchar(320), PK | `email:correo` o `ip:dirección` |
| `failed_count` | entero, default 0 | |
| `window_started_at` | timestamptz | Inicio de la ventana de 15 minutos |
| `locked_until` | timestamptz, nulo | Fin del bloqueo |

### 6.6 `ticket_attachments`

| Columna | Tipo | Regla |
|---|---|---|
| `id` | entero identity, PK | |
| `ticket_id` | FK `tickets.id`, `ON DELETE RESTRICT` | Índice |
| `comment_id` | FK `ticket_comments.id`, `ON DELETE RESTRICT`, nulo | Índice. Nulo si la imagen es del ticket y no de un comentario |
| `autor_id` | FK `users.id`, `ON DELETE RESTRICT` | Quién la subió |
| `nombre_original` | varchar(200) | El nombre que traía el archivo, ya saneado. No se usa como ruta |
| `almacenado` | varchar(64), único | Nombre generado en disco. No sale en el JSON |
| `tipo_mime` | varchar(40) | Decidido por la firma del archivo |
| `tamano_bytes` | entero | |
| `created_at` | timestamptz | |

No hay endpoint para borrar una imagen. Subir una no escribe un evento.

## 7. La API

Base: mismo origen que el sitio. Prefijo de negocio: `/api/v1`. Salud: `/api/health`, fuera de ese prefijo.

Veintitrés endpoints.

Todas las respuestas de negocio son JSON. Las fechas salen en ISO 8601 con zona horaria. Los errores de negocio son `{"detail":"mensaje"}`. Un cuerpo que no cumple el esquema es 422 y `detail` es una lista de objetos con `loc` y `msg`; la pantalla toma el último tramo de `loc` como nombre del campo.

Cualquier `POST`, `PUT`, `PATCH` o `DELETE` exige que la cookie `csrf_token` y la cabecera `X-CSRF-Token` coincidan. `GET` no. Si fallan: 403 “CSRF token inválido”. El frontend pide el token, lo guarda en memoria (no en `localStorage`) y, si recibe ese 403, lo renueva una vez y reintenta.

Sin cookie de sesión válida, o con un usuario borrado o inactivo: 401 “No autenticado”. La cookie mala, caducada o firmada con otro secreto también es 401.

Paginación de los listados de la API: query `limit` (entero, mínimo 1, máximo 100, default 50) y `offset` (entero ≥ 0, default 0). La respuesta de una página siempre trae `items`, `total`, `limit` y `offset`.

En producción (`APP_ENV` distinto de `development`, y el ejemplo ya dice `production`) no existen `/docs`, `/redoc` ni `/openapi.json`. `debug` está apagado siempre.

### 7.1 `GET /api/health`

Sin sesión. Sin cuerpo.

| Caso | HTTP | Cuerpo |
|---|---|---|
| La base responde | 200 | `{"status":"ok"}` |
| La base no responde | 503 | `{"detail":"Base de datos no disponible"}` |

El fallo de base se anota en el log del backend. Al cliente no se le manda la traza.

### 7.2 `GET /api/v1/auth/csrf`

Sin sesión. Sin cuerpo.

200:

```json
{"csrf_token":"<cadena url-safe de 32 bytes>"}
```

También escribe la cookie `csrf_token` con el mismo valor, path `/`, SameSite=Lax, `Secure` solo si `COOKIE_SECURE=true`.

### 7.3 `POST /api/v1/auth/login`

Cuerpo:

```json
{"email":"ada@example.com","password":"clave-segura-12"}
```

`email` de 1 a 254 caracteres. `password` de 1 a 128. El servicio recorta y pasa el correo a minúsculas. No revela si el correo existe.

200: objeto usuario (sección 7.6) y cookie `access_token`. 401, 429 y 403 como en la sección 5.2. 422 si falta un campo o se pasa de largo.

### 7.4 `POST /api/v1/auth/logout`

Sin cuerpo. Exige CSRF. No exige una sesión válida: borra la cookie `access_token` y responde **204 sin cuerpo**.

### 7.5 `GET /api/v1/auth/me`

Exige sesión. 200: el usuario actual. 401 si no hay sesión útil. Esta ruta sí responde aunque `debe_cambiar_password` sea verdadero, porque si no la pantalla de cambio de clave no sabría quién es.

### 7.6 Forma de un usuario

La usan login, `/me`, el alta y la modificación. Nunca incluye `password` ni `password_hash`.

```json
{
  "id": 1,
  "nombre": "Ada Lovelace",
  "email": "ada@example.com",
  "rol": "tecnico",
  "activo": true,
  "debe_cambiar_password": false,
  "created_at": "2026-11-30T18:00:00Z"
}
```

`rol` es `tecnico` o `cliente`.

### 7.7 `POST /api/v1/auth/change-password`

Exige sesión y CSRF. No exige haber cambiado ya la clave: es precisamente la salida de ese estado.

```json
{"current_password":"clave-temporal-12","new_password":"clave-nueva-distinta"}
```

`current_password` de 1 a 128. `new_password` de 12 a 128.

| Caso | HTTP | `detail` |
|---|---|---|
| Correcto | 204 | sin cuerpo. `debe_cambiar_password` queda en falso |
| La actual no coincide | 400 | La contraseña actual no es correcta |
| La nueva es igual a la actual | 400 | La contraseña nueva debe ser distinta |
| Nueva fuera de 12–128 | 422 | error de validación |

### 7.8 `GET /api/v1/users`

Solo técnico con la clave ya cambiada.

Query: `limit`, `offset`.

200:

```json
{
  "items": ["<UserRead>"],
  "total": 2,
  "limit": 50,
  "offset": 0
}
```

La pantalla pide `limit=100`. Cliente: 403. Sin sesión: 401. Clave temporal: 403.

### 7.9 `POST /api/v1/users`

Solo técnico con la clave ya cambiada. **201** y el usuario creado.

```json
{
  "nombre": "Grace Hopper",
  "email": "grace@example.com",
  "password": "clave-temporal-12",
  "rol": "cliente"
}
```

| Campo | Regla |
|---|---|
| `nombre` | 1–120, se recorta, no puede quedar vacío. Mensaje: “El nombre es obligatorio” |
| `email` | 3–254, minúsculas, forma `algo@dominio.tld`. Si no: “El correo no es válido” |
| `password` | 12–128 |
| `rol` | `tecnico` o `cliente` |

La cuenta nace activa y con `debe_cambiar_password: true`. Correo repetido: 409 “Ese correo ya está registrado”.

### 7.10 `PATCH /api/v1/users/{user_id}`

Solo técnico con la clave ya cambiada. Todos los campos son opcionales; se envían solo los que cambian.

```json
{"nombre":"Grace H.","rol":"tecnico","activo":false}
```

No cambia correo ni contraseña. No hay endpoint para que un técnico resetee la clave de otro.

| Caso | HTTP | `detail` |
|---|---|---|
| Actualizado | 200 | el usuario |
| Id que no existe | 404 | Usuario no encontrado |
| Desactivar o pasar a cliente al último técnico activo | 409 | Debe quedar al menos un técnico activo |
| Cliente quien llama | 403 | No autorizado |

`user_id` va en la ruta, entero.

### 7.11 `GET /api/v1/tickets`

Sesión con la clave ya cambiada. Un cliente solo recibe filas propias aunque pida filtros de otros.

Query, todas opcionales y sumadas con AND:

| Parámetro | Regla |
|---|---|
| `limit` | 1–100, default 50 |
| `offset` | ≥ 0, default 0 |
| `estado` | `abierto`, `pendiente_aprobacion`, `aprobado`, `en_progreso`, `esperando_cliente`, `cerrado` |
| `prioridad` | `baja`, `media`, `alta`, `urgente` |
| `asignado_a` | entero ≥ 1 |
| `sin_asignar` | boolean. Si es verdadero, gana sobre `asignado_a` |
| `q` | hasta 200 caracteres. `ILIKE` sobre el título. `%` y `_` se tratan como letras, no como comodines |

200: página de tickets (forma en 7.14). Un valor de enum imposible es 422.

### 7.12 `POST /api/v1/tickets`

Sesión con la clave ya cambiada. Cliente o técnico. **201**.

```json
{
  "titulo": "No imprime la impresora del pasillo",
  "descripcion": "Desde esta mañana sale la hoja en blanco.",
  "prioridad": "media",
  "categoria": "hardware"
}
```

| Campo | Regla |
|---|---|
| `titulo` | 1–200, recortado. Vacío: “El título es obligatorio” |
| `descripcion` | 1–8000, recortada. Vacía: “La descripción es obligatoria” |
| `prioridad` | uno de los cuatro valores |
| `categoria` | 1–80, recortada. Vacía: “La categoría es obligatoria” |

El servidor fija `estado = abierto`, `asignado_a = null`, `creado_por` = quien llama. El cliente no puede abrir el ticket a nombre de otra persona ni mandar un estado inicial. Escribe el evento `creado`.

**201** devuelve el ticket creado, con la forma de la sección 7.14. No devuelve solo el id.

```json
{
  "id": 3,
  "titulo": "No imprime la impresora del pasillo",
  "descripcion": "Desde esta mañana sale la hoja en blanco.",
  "estado": "abierto",
  "prioridad": "media",
  "categoria": "hardware",
  "creado_por": 4,
  "asignado_a": null,
  "aprobador_id": null,
  "aprobacion_titulo": null,
  "aprobacion_descripcion": null,
  "creador_nombre": "Grace Hopper",
  "asignado_nombre": null,
  "aprobador_nombre": null,
  "created_at": "2026-11-30T18:00:00Z",
  "updated_at": "2026-11-30T18:00:00Z",
  "closed_at": null
}
```

### 7.13 `GET /api/v1/tickets/{ticket_id}`

Sesión con la clave ya cambiada. 200: un ticket. Un cliente lo recibe si lo creó o si es `aprobador_id`. Cualquier otro cliente, o un id que no existe: 404 “Ticket no encontrado”. `ticket_id` es entero de ruta.

### 7.14 Forma de un ticket

```json
{
  "id": 1,
  "titulo": "No imprime la impresora del pasillo",
  "descripcion": "Desde esta mañana sale la hoja en blanco.",
  "estado": "en_progreso",
  "prioridad": "media",
  "categoria": "hardware",
  "creado_por": 4,
  "asignado_a": 1,
  "aprobador_id": null,
  "aprobacion_titulo": null,
  "aprobacion_descripcion": null,
  "creador_nombre": "Grace Hopper",
  "asignado_nombre": "Ada Lovelace",
  "aprobador_nombre": null,
  "created_at": "2026-11-30T18:00:00Z",
  "updated_at": "2026-11-30T19:00:00Z",
  "closed_at": null
}
```

`asignado_a` y `asignado_nombre` son `null` si nadie lo tiene. `aprobador_id`, `aprobacion_titulo`, `aprobacion_descripcion` y `aprobador_nombre` son `null` hasta que se pide aprobación. `closed_at` es `null` hasta el cierre. Los nombres salen del join; no se mandan en el alta.

La página:

```json
{"items": ["<TicketRead>"], "total": 3, "limit": 8, "offset": 0}
```

### 7.15 `PATCH /api/v1/tickets/{ticket_id}`

Solo técnico con la clave ya cambiada. Cuerpo obligatorio: `{"estado":"en_progreso"}`. No edita título, descripción, categoría ni prioridad. Esas piezas quedan como se escribieron al crear.

| Caso | HTTP | `detail` |
|---|---|---|
| Transición válida | 200 | el ticket, con `closed_at` si quedó cerrado |
| El estado enviado es el que ya tiene, por ejemplo `en_progreso` → `en_progreso` | 409 | Transición de estado no permitida. La fila no cambia y no hay evento |
| Transición imposible, o cerrar lo ya cerrado | 409 | Transición de estado no permitida |
| No existe | 404 | Ticket no encontrado |
| Cliente | 403 | No autorizado |

### 7.16 `PATCH /api/v1/tickets/{ticket_id}/asignacion`

Solo técnico con la clave ya cambiada. Cuerpo: `{"asignado_a": 1}` o `{"asignado_a": null}`. Un entero menor que 1 es 422 “El técnico no es válido”. El resto de casos está en la sección 5.6. 200 devuelve el ticket.

### 7.17 `GET /api/v1/tickets/{ticket_id}/comments`

Sesión con la clave ya cambiada. Query `limit` y `offset`. Antes de listar comprueba el ticket con la misma regla de dueño: un ajeno es 404 y no se filtra la lista “vacía”.

200:

```json
{
  "items": [
    {
      "id": 1,
      "ticket_id": 1,
      "autor_id": 4,
      "autor_nombre": "Grace Hopper",
      "mensaje": "Sigue sin imprimir.",
      "created_at": "2026-11-30T18:30:00Z"
    }
  ],
  "total": 1,
  "limit": 100,
  "offset": 0
}
```

La pantalla de detalle pide `limit=100`.

### 7.18 `POST /api/v1/tickets/{ticket_id}/comments`

Sesión con la clave ya cambiada. Un cliente comenta los que creó y aquellos en los que es quien aprueba. **201**.

```json
{"mensaje":"Ya reinicié la impresora."}
```

`mensaje` de 1 a 4000, recortado. Vacío: 422 “El mensaje es obligatorio”. Ticket ajeno o inexistente: 404 “Ticket no encontrado”. Quien fue elegido para aprobar sí puede comentar ese ticket. Se permite con el ticket cerrado. No crea evento.

**201** devuelve el comentario creado, un solo objeto, no una página:

```json
{
  "id": 2,
  "ticket_id": 1,
  "autor_id": 4,
  "autor_nombre": "Grace Hopper",
  "mensaje": "Ya reinicié la impresora.",
  "created_at": "2026-11-30T18:40:00Z"
}
```

### 7.19 `POST /api/v1/tickets/{ticket_id}/aprobacion`

Solo técnico con la clave ya cambiada. **200**, no 201: no crea un ticket, cambia el que ya existe.

```json
{
  "aprobador_id": 4,
  "titulo": "El ticket #3 necesita aprobación",
  "descripcion": "El ticket #3 necesita aprobación. Puede ver más detalles del ticket en el apartado Detalle del ticket."
}
```

| Campo | Regla |
|---|---|
| `aprobador_id` | entero ≥ 1. Tiene que existir y estar activo |
| `titulo` | 1–200, recortado. Vacío: “El título es obligatorio” |
| `descripcion` | 1–4000, recortada. Vacía: “La descripción es obligatoria” |

200:

```json
{"ticket": "<TicketRead>", "correo_enviado": true}
```

| Caso | HTTP | `detail` |
|---|---|---|
| Ticket abierto y usuario activo | 200 | el ticket en `pendiente_aprobacion` y si el correo salió |
| El ticket no está abierto | 409 | Solo se puede pedir aprobación de un ticket abierto |
| El usuario existe pero está inactivo | 409 | Solo se puede pedir aprobación a un usuario activo |
| El id de usuario no existe | 404 | Usuario no encontrado |
| El ticket no existe | 404 | Ticket no encontrado |
| Quien llama no es técnico | 403 | No autorizado |

El correo usa la biblioteca estándar de Python, sin una dependencia nueva. Sale a quien aprueba y, si es otra persona, a quien abrió el ticket. El asunto es el título. Si `SMTP_HOST` o `SMTP_FROM` están vacíos, o el envío falla, `correo_enviado` es `false` y la solicitud igual queda guardada. La contraseña SMTP no se escribe en el log.

### 7.20 `POST /api/v1/tickets/{ticket_id}/aprobar`

Sesión con la clave ya cambiada. Sin cuerpo. **200**: el ticket en estado `aprobado`.

| Caso | HTTP | `detail` |
|---|---|---|
| Lo llama la persona elegida y está pendiente | 200 | el ticket |
| No está pendiente | 409 | Este ticket no está pendiente de aprobación |
| Lo llama otra persona que sí puede ver el ticket | 403 | No autorizado |
| Un cliente que no es el creador ni quien aprueba, o el id no existe | 404 | Ticket no encontrado |

### 7.21 Imágenes

Quien puede ver el ticket puede listar, subir y descargar sus imágenes. Un ticket ajeno sigue en 404. Sirve para el ticket y para un comentario.

| Método | Ruta | Qué hace |
|---|---|---|
| `GET` | `/api/v1/tickets/{id}/attachments` | Página de metadatos. `limit` y `offset`, máximo 100 |
| `POST` | `/api/v1/tickets/{id}/attachments` | `multipart`: campo `file` y, si la imagen es de un comentario, `comment_id`. **201** con el metadato |
| `GET` | `/api/v1/tickets/{id}/attachments/{attachment_id}` | La imagen, `Content-Type` según la firma. No es un archivo público |

El archivo se guarda en el volumen `adjuntos`, montado en el backend en `/data/adjuntos`. Caddy no lo sirve. El nombre en disco es un identificador generado, no el nombre original. Se aceptan JPEG, PNG y WebP mirando los primeros bytes, no la extensión. Cada archivo pesa como máximo 5 MB. Un ticket admite 5 imágenes propias y cada comentario 3. Pasarse del cupo es 409. Un archivo que no es imagen es 422. Uno más grande es 413. Hace falta la librería `python-multipart` solo para leer ese formulario. `pg_dump` no copia estas imágenes: al restaurar la base hay que conservar el volumen.

En la pantalla, la miniatura aparece en el ticket o debajo del comentario. Al pulsarla se abre encima de la página, casi a pantalla completa. Acercar y Alejar cambian el tamaño de 100 % a 300 %, de 25 % en 25 %. El porcentaje vuelve a 100 %. Se cierra con Cerrar, con Escape o pulsando la zona oscura. Con la imagen ampliada se puede desplazar para leer, por ejemplo, un número de factura.

## 8. Seguridad, resumida para operar

- Argon2id. La contraseña no se registra en logs ni vuelve en JSON. La de SMTP tampoco se registra.
- JWT HS256, claim `sub` = id del usuario, caducidad 60 minutos (`JWT_TTL_MINUTES`). Secreto solo en `JWT_SECRET`, mínimo 32 caracteres.
- Cookie `access_token`: HttpOnly, SameSite=Lax, `Secure` según `COOKIE_SECURE`. No va a `localStorage`.
- CSRF de doble envío en todo método que modifica.
- Tope de intentos descrito en 5.2.
- Consultas del ORM, parametrizadas. No hay SQL armado por concatenación.
- Errores de negocio: una frase en `detail`. Sin traza al navegador.
- Producción: sin `/docs`. El health público solo dice `ok` o que la base no está.

`COOKIE_SECURE` tiene que ser `false` mientras se pruebe por `http://localhost`. En el dominio con HTTPS tiene que ser `true`. Si queda en false sobre HTTPS la cookie viaja igual, pero el navegador no la trata como segura; si queda en true sobre HTTP, el navegador no la guarda y nadie puede entrar.

## 9. Publicar en el servidor de producción

Hace falta un servidor propio con Docker Engine y Compose v2. Del firewall solo salen a internet los puertos 80 y 443, hacia el contenedor de Caddy. PostgreSQL publica `127.0.0.1:5432` en el propio servidor, para TablePlus u otra herramienta local. No hay que abrir 5432 en el firewall. Desde otro equipo se entra con el túnel SSH de TablePlus hacia `localhost:5432` de ese servidor. El usuario, la base y la clave son `POSTGRES_USER`, `POSTGRES_DB` y `POSTGRES_PASSWORD`.

Pasos:

1. Clonar el repositorio en el servidor, por ejemplo `/opt/sistema-tickets`.
2. `cp .env.example .env`.
3. `POSTGRES_PASSWORD`: una clave larga. La misma clave dentro de `DATABASE_URL`. El host de esa URL es el nombre del servicio, `db`, no `localhost`.
4. `POSTGRES_USER` y `POSTGRES_DB` pueden quedarse en `tickets` si no hay motivo para cambiarlos. Si se cambian, hay que cambiarlos en los dos sitios de la URL.
5. `JWT_SECRET`: otra cadena aleatoria, mínimo 32 caracteres, distinta de cualquier ejemplo.
6. `JWT_TTL_MINUTES=60`, salvo una decisión contraria.
7. `APP_ENV=production`.
8. `SITE_ADDRESS`: el dominio solo, sin esquema. Ejemplo: `tickets.ejemplo.com`. Caddy pide el certificado con eso. `http://localhost` es únicamente para la máquina de desarrollo y apaga el HTTPS automático.
9. `COOKIE_SECURE=true`.
10. `BACKUP_RETENTION_DAYS`: un entero del 7 al 14. Si se omite, el script usa 14.
11. `BACKUP_OFFSITE_DIR`: una carpeta que no esté en el mismo disco (otro disco, NFS, o un montaje). Si se deja vacía, la copia queda solo en el servidor y el script lo avisa por la salida de error, pero la copia local sí se hace.
12. Correo de aprobación, opcional. `SMTP_HOST` vacío deja la solicitud en el panel y no envía nada. Para enviarlo: `SMTP_HOST`, `SMTP_PORT` (587), `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS=true` y `PUBLIC_BASE_URL` con la dirección pública, sin barra final (por ejemplo `https://tickets.ejemplo.com`).
13. `docker compose up -d --build`.
14. Comprobar `https://el-dominio/api/health`.
15. Crear el primer técnico con el comando de la sección 5.1.
16. Entrar por el navegador, crear al resto de técnicos y a los clientes.
17. Instalar el cron de la sección 10. El usuario de esa línea tiene que poder hablar con Docker.

Actualizar después:

```sh
git pull
docker compose up -d --build
```

Las migraciones corren solas al arrancar el backend. No hace falta un paso manual de Alembic en el servidor.

Variables que el proceso lee. Las de SMTP pueden quedar vacías: el sitio arranca igual y la aprobación queda solo en el panel.

| Variable | Uso |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://usuario:clave@db:5432/base` |
| `APP_ENV` | `production` oculta la documentación interactiva. `development` la muestra |
| `JWT_SECRET` | Firma de la cookie. Mínimo 32 |
| `JWT_TTL_MINUTES` | Default 60 |
| `COOKIE_SECURE` | `true` o `false` |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Las consume el contenedor de PostgreSQL. Deben coincidir con la URL |
| `SITE_ADDRESS` | La consume Caddy |
| `BACKUP_RETENTION_DAYS`, `BACKUP_OFFSITE_DIR` | Solo las leen los scripts de copia, desde el entorno o desde `.env` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TLS` | Correo de una solicitud de aprobación. Sin host o sin remitente, la solicitud se guarda y el correo no sale |
| `PUBLIC_BASE_URL` | Dirección pública, sin barra final. Se añade al cuerpo del correo |
| `ATTACHMENTS_DIR` | Carpeta de las imágenes dentro del contenedor. Por defecto `/data/adjuntos` |
| `ATTACHMENT_MAX_BYTES` | Tope de cada archivo. Por defecto 5242880 (5 MB) |

`.env` no se commitea.

El archivo `netlify.toml` construye el frontend con Node 24.11.1 y publica `frontend/dist`. No levanta la API ni la base. No es el procedimiento de producción de este sistema.

## 10. Copias y restauración

Cada ejecución de `sh backups/backup.sh` hace `pg_dump` en formato custom dentro del contenedor `db`, copia el archivo al host como `backups/tickets-AAAAMMDDTHHMMSSZ.dump` y borra los `tickets-*.dump` con más días que `BACKUP_RETENTION_DAYS`. Si `BACKUP_OFFSITE_DIR` tiene valor, copia también ahí y aplica la misma retención. Un valor fuera de 7–14 aborta el script sin borrar nada.

Los `*.dump` están en `.gitignore`. No se suben al repositorio.

Cron de ejemplo, 02:15 todos los días:

```cron
15 2 * * * cd /opt/sistema-tickets && sh backups/backup.sh >> /var/log/tickets-backup.log 2>&1
```

Restaurar sustituye la base actual. Hay que escribir la confirmación. El script para backend y Caddy, restaura en una sola transacción (`pg_restore --clean --if-exists --no-owner --exit-on-error --single-transaction`) y los vuelve a levantar. Si el archivo no existe, no es `.dump`, o falta la confirmación, no detiene el sitio.

```sh
RESTORE_CONFIRM=si sh backups/restore.sh backups/tickets-20261130T021500Z.dump
```

Sin `RESTORE_CONFIRM=si` el mensaje es: “Esto reemplaza los datos actuales. Vuelve a lanzarlo con RESTORE_CONFIRM=si.” Si `pg_restore` falla dentro de la transacción, la base queda como estaba y el sitio se levanta otra vez.

Durante el desarrollo se ejecutó el script de copia contra la base local, se comprobó que un archivo de 20 días desaparece, y un dump se restauró en una base temporal (`tickets_phase7_check`) que contenía 3 tickets. Esa base temporal se eliminó. No se ejecutó `restore.sh` contra la base que usa el sitio.

## 11. Pruebas

Hay pruebas automáticas. No son un adorno: las de permisos están escritas junto a la función.

Inventario actual: **56 pruebas de backend** (pytest) y **4 de frontend** (Vitest). No es la misma corrida en todas las fases:

- Fase 6: 46 de backend y 4 de frontend, en verde. Esas 50 cuentas (46 + 4) son de esa fase.
- Fase 7: no añadió pytest y no volvió a lanzarlas. La copia se comprobó a mano, como dice la sección 10.
- Fase 8: el backend se volvió a lanzar contra una base aislada `tickets_test`. Son 50 pruebas de backend: las 46 anteriores más 4 de aprobación. La primera pasada falló solo porque el test de la cabeza de Alembic seguía esperando la revisión anterior. Corregido el identificador, esa prueba y las 4 de aprobación pasaron. Las demás ya habían pasado en esa misma pasada, antes del cambio de una línea. Las 4 de frontend no se volvieron a lanzar en la fase 7 ni en la 8.
- Fase 9: la suite de backend se volvió a lanzar contra `tickets_test` y terminó en verde. Son 56 pruebas: las 50 anteriores, una del modelo de imágenes y 5 de permisos y validación de adjuntos. Las 4 de frontend no cambiaron.

Las pruebas que tocan datos no usan la base de desarrollo ni la de producción. Si `DATABASE_URL` no apunta a una base cuyo nombre es exactamente `tickets_test`, esas pruebas se saltan. Salud, modelos y parte de la migración sí corren sin esa base.

Cómo lanzarlas, desde la raíz del repositorio:

```powershell
docker compose run --rm --no-deps backend pytest
docker compose run --rm --no-deps backend ruff check app tests alembic/versions
docker compose run --rm --no-deps backend black --check app tests alembic/versions
docker compose run --rm --no-deps --entrypoint npm frontend test
```

El `pytest` de esa primera línea, contra el `.env` de desarrollo, deja en skip las que exigen `tickets_test`. Para ejecutarlas de verdad hace falta una base aislada con ese nombre, en una red de Docker aparte, nunca el servicio `db` del compose de trabajo.

### 11.1 Backend, por archivo

`backend/tests/test_health.py` (3, no necesitan `tickets_test`):

- `test_health_ok`: 200 y `status = ok`.
- `test_health_database_unavailable`: 503 si la base falla.
- `test_docs_hidden_outside_development`: `/docs` no está cuando el entorno no es development.

`backend/tests/test_models.py` (7, miran el esquema en memoria):

- Existen las tablas del dominio.
- Columnas y restricciones de `users`, incluido el correo en minúsculas.
- Los tres enums y sus valores.
- Índices y claves de `tickets`.
- Comentarios, eventos e índices por `ticket_id`.
- Columnas, índices y claves `RESTRICT` de `ticket_attachments`.
- Las relaciones de SQLAlchemy resuelven.

`backend/tests/test_migration.py` (3):

- Hay una sola cabeza de Alembic.
- El SQL offline crea el dominio y el downgrade lo borra.
- `upgrade` contra `tickets_test` coincide con los modelos y `downgrade` limpia. Esta sí exige la base aislada.

`backend/tests/test_auth.py` (13, exigen `tickets_test`):

- El hash de Argon2 verifica y no guarda el texto plano.
- Una contraseña de alta con menos de 12 caracteres se rechaza.
- El login deja la cookie.
- Correo inexistente y clave mala devuelven el mismo 401.
- Un usuario inactivo no entra.
- Tras los intentos fallidos hay bloqueo.
- Sin sesión, 401.
- Sin CSRF, 403.
- Un cliente no lista, no crea y no modifica usuarios.
- Un técnico que aún debe cambiar la clave no administra usuarios.
- No se puede quitar al último técnico activo.
- Logout cierra la sesión.
- El comando de consola no duplica un correo.

`backend/tests/test_tickets.py` (10, exigen `tickets_test`):

- Título vacío, 422.
- Un cliente crea y en el listado solo ve lo suyo.
- Un cliente que pide el id de otro recibe 404.
- Un cliente no cambia el estado.
- Un técnico ve y cierra el de cualquiera.
- Una transición ilegal es 409.
- Un id desconocido es 404.
- Sin sesión, 401.
- Con la clave temporal no se puede crear.
- Los filtros (`q` incluido, con `%` tratado como letra) no enseñan tickets ajenos.

`backend/tests/test_comments.py` (11, exigen `tickets_test`):

- Mensaje vacío, inválido.
- La asignación acepta `null` y rechaza 0.
- Un cliente comenta en el suyo.
- Un cliente no comenta en el de otro (404).
- Un técnico comenta cualquiera, incluso cerrado.
- Un cliente no asigna.
- Un técnico asigna y luego quita la asignación.
- Asignar a un cliente, a un técnico inactivo o a un id inexistente falla como está especificado (409, 409 y 404).
- Comentar en un ticket desconocido es 404.
- Sin sesión, 401.
- Con la clave temporal no se comenta.

`backend/tests/test_aprobacion.py` (4, exigen `tickets_test`):

- Un cliente no puede pedir aprobación (403).
- Quien no creó el ticket no lo ve (404) hasta que lo eligen. Después lo ve, lo lista y lo aprueba. Quien lo abrió no puede aprobarlo. Mientras está pendiente, el técnico no lo pasa a `en_progreso` (409). Después de `aprobado`, sí.
- Sin SMTP la solicitud queda en `pendiente_aprobacion` y `correo_enviado` es falso.
- Un ticket que no está abierto no admite otra solicitud (409).

`backend/tests/test_attachments.py` (5, exigen `tickets_test`):

- Un cliente sube, lista y descarga la imagen de su ticket. El nombre en disco no es el original. Sigue pudiendo subirla con el ticket cerrado.
- Un cliente no lista, no sube y no descarga la imagen de otro (404). Un técnico sí la descarga.
- La imagen de un comentario guarda `comment_id`. Un comentario de otro ticket es 404.
- Un archivo que no es imagen es 422. Uno que supera el tope es 413. Pasarse del cupo es 409.
- Sin sesión, 401. Sin CSRF, 403.

### 11.2 Frontend

`frontend/src/features/forms.test.ts` (3):

- El alta de ticket exige título, descripción y categoría.
- Un ticket completo pasa la validación.
- Un comentario vacío y una clave corta se rechazan.

`frontend/src/pages/LoginPage.test.tsx` (1):

- La pantalla de ingreso se muestra y refleja el estado del servidor.

La validación de la pantalla no sustituye a la de la API. Las dos corren. Los límites coinciden: título 200, descripción 8000, categoría 80, mensaje 4000, nombre 120, correo con la misma forma general, contraseña de alta y de cambio entre 12 y 128.

## 12. Interfaz, en corto, para no prometer de más

Textos en español, centralizados. El fondo es la fotografía del panel, desenfocada, para que no se lea como una pantalla falsa. El logo es el wordmark ancho, no un recuadro cuadrado.

El panel no calcula tendencias. Seis consultas reales de conteo (una por estado, `limit` 1, se usa `total`), la cola de 5 y, para el técnico, 4 asignados.

Tiempo relativo en español (“Hace 16 min”), calculado en el navegador a partir de `updated_at`.

No hay:

- más formatos de adjunto que JPEG, PNG y WebP;
- avisos por correo distintos de la solicitud de aprobación;
- pantalla ni API de historial, aunque los eventos se escriben;
- edición del título, la descripción, la categoría o la prioridad de un ticket ya creado;
- borrado de tickets o de usuarios;
- más de dos roles;
- registro público;
- “olvidé mi contraseña”;
- exportación, reportes o tableros aparte;
- aplicación nativa.

## 13. Mapa del repositorio

```
sistema-tickets/
├── docker-compose.yml      # caddy, backend, frontend, db
├── .env.example            # plantilla; .env no se versiona
├── Caddyfile en caddy/     # /api al backend, el resto a /srv
├── backups/backup.sh
├── backups/restore.sh
├── DOCUMENTACION.md        # este archivo
├── AGENTS.md               # reglas de construcción
├── backend/app/
│   ├── api/v1/             # auth, users, tickets, comments, attachments
│   ├── services/           # reglas
│   ├── repositories/       # SQL
│   ├── models/             # tablas
│   ├── schemas/            # JSON de entrada y salida
│   └── cli.py              # create-tecnico
├── backend/alembic/versions/
├── backend/tests/
└── frontend/src/
    ├── pages/              # pantallas
    ├── routes/             # rutas y guardas de rol
    ├── api/                # cliente HTTP
    └── features/           # validación y sesión
```

## 14. Comandos que un técnico de sistemas va a usar

Desarrollo o servidor, desde la raíz:

```powershell
docker compose up -d --build
docker compose ps
docker compose logs -f backend
docker compose run --rm backend python -m app.cli create-tecnico --nombre "Nombre" --email correo@ejemplo.com --password "una-clave-de-12"
```

Copia y restauración, en el servidor (shell POSIX):

```sh
sh backups/backup.sh
RESTORE_CONFIRM=si sh backups/restore.sh backups/tickets-FECHA.dump
```

Salud:

```text
GET /api/health
→ {"status":"ok"}
```
