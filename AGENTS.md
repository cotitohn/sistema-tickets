# Reglas del proyecto: Sistema de Tickets IT

Lee este archivo completo antes de escribir o modificar código. Si una petición contradice estas reglas, avísame antes de proceder.

## 1. Contexto del proyecto

Sistema web interno de tickets de soporte IT.

- Máximo ~50 usuarios: 3 técnicos y el resto clientes.
- Se publica en un dominio propio, desplegado con Docker en un servidor propio.
- Base de datos PostgreSQL local en el mismo servidor.
- **Es un monolito modular. NO uses microservicios**: una sola API backend, un solo frontend, una sola base de datos. No propongas colas, brokers, API gateways ni Kubernetes salvo que lo pida explícitamente.

## 2. Stack (versiones fijas)

Fija las versiones exactas en `requirements.txt` / `package.json` / `docker-compose.yml` al crear el proyecto y no las cambies sin avisarme. No uses APIs de versiones anteriores.

| Capa | Tecnología |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x (estilo 2.0, `select()`), Alembic |
| Servidor | Uvicorn (producción: Gunicorn con workers Uvicorn) |
| Base de datos | PostgreSQL 16 (contenedor, red interna, volumen persistente) |
| Frontend | React + TypeScript (modo estricto) + Vite, React Router, TanStack Query |
| Estilos | Tailwind CSS |
| Proxy | Caddy (HTTPS automático) |
| Tests | pytest + httpx (backend), Vitest + Testing Library (frontend) |
| Calidad | ruff + black (Python), ESLint + Prettier (TS) |

## 3. Arquitectura

```
Internet → Caddy (80/443, HTTPS)
             ├── /api/*  → backend (FastAPI)
             └── /*      → frontend (build estático de React)
backend → PostgreSQL (solo red interna de Docker, nunca expuesto)
```

- Frontend y API se sirven bajo el **mismo dominio** (Caddy enruta `/api`), así se evita CORS y se simplifica la seguridad de cookies.
- Solo Caddy publica puertos. `db` y `backend` solo en la red interna.
- La lógica de negocio vive en el backend. El frontend nunca es la barrera de seguridad.

## 4. Estructura de carpetas

```
proyecto/
├── docker-compose.yml
├── .env.example            # nunca commitear .env
├── AGENTS.md
├── caddy/Caddyfile
├── backups/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/           # config, seguridad, dependencias, permisos
│   │   ├── db/             # engine, sesión, base declarativa
│   │   ├── models/         # modelos SQLAlchemy
│   │   ├── schemas/        # esquemas Pydantic
│   │   ├── repositories/   # acceso a datos (consultas)
│   │   ├── services/       # lógica de negocio
│   │   └── api/v1/         # routers: auth, users, tickets, comments
│   └── tests/
└── frontend/
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── api/            # cliente HTTP y hooks de TanStack Query
        ├── components/
        ├── pages/
        ├── features/       # auth, tickets, users
        ├── routes/         # rutas protegidas por rol
        └── types/
```

Flujo en backend: **router → service → repository → modelo**. Los routers no contienen lógica de negocio ni consultas SQL.

## 5. Roles y permisos

Solo existen **dos roles**: `tecnico` y `cliente`. No inventes otros.

| Acción | Cliente | Técnico |
|---|---|---|
| Crear ticket | Sí | Sí |
| Ver tickets | **Los que él creó y aquellos en los que es quien aprueba** | Todos |
| Ver estado de sus tickets | Sí | Sí |
| Comentar | Solo en los suyos | En todos |
| Cambiar estado / cerrar | **No** | Sí |
| Asignar ticket | No | Sí |
| Crear / desactivar usuarios | **No** | Sí |

Reglas obligatorias:

1. **No hay registro público.** Solo un técnico crea cuentas. No crees endpoint ni pantalla de auto-registro.
2. **El filtro por propietario se aplica en el backend, a nivel de consulta** (`creado_por = :usuario_actual OR aprobador_id = :usuario_actual`) para clientes. Un cliente que pida el ID de un ticket ajeno recibe **404** (no 403, para no revelar que existe). Quien aprueba sigue sin ver el resto.
3. Los permisos se implementan como dependencias de FastAPI reutilizables (`require_tecnico`, `get_current_user`), no con `if` repartidos por los routers.
4. Ocultar botones en el frontend es solo UX; la autorización real siempre se valida en la API.
5. Un técnico no puede borrarse ni degradarse a sí mismo si es el último técnico activo.
6. El primer técnico se crea con un comando de gestión/seed (`python -m app.cli create-tecnico`), no por un endpoint abierto.

## 6. Modelo de datos

- **users**: id, nombre, email (único, minúsculas), password_hash, rol (enum `tecnico|cliente`), activo, debe_cambiar_password, created_at
- **tickets**: id, titulo, descripcion, estado (enum), prioridad (enum), categoria, creado_por (FK users), asignado_a (FK users, nullable), aprobador_id (FK users, nullable), aprobacion_titulo, aprobacion_descripcion, created_at, updated_at, closed_at
- **ticket_comments**: id, ticket_id, autor_id, mensaje, created_at
- **ticket_events** (historial): id, ticket_id, actor_id, tipo, detalle, created_at
- **ticket_attachments**: id, ticket_id, comment_id (nulo si la imagen es del ticket), autor_id, nombre_original, almacenado (nombre generado), tipo_mime, tamano_bytes, created_at

Estados: `abierto → en_progreso → esperando_cliente → cerrado`. El valor inicial es `abierto`. Desde `abierto` también se puede pedir aprobación: el técnico elige un usuario activo, un título y una descripción, y el ticket pasa a `pendiente_aprobacion`. En la pantalla escribe nombre o correo y la lista se filtra. El correo se intenta enviar a esa persona y a quien abrió el ticket, con la biblioteca estándar (`smtplib`); si `SMTP_HOST` o `SMTP_FROM` están vacíos, la solicitud se guarda igual y `correo_enviado` es falso. Quien debe aprobar ve el ticket aunque no lo haya creado, también después de aprobar. Solo esa persona lo pasa a `aprobado`. Desde `aprobado` el técnico sigue a `en_progreso` o `cerrado`. Mientras está `pendiente_aprobacion` no se puede empezar a trabajarlo. Las transiciones se validan en el `service`, no en el router. Solo técnicos cambian el estado de trabajo; la aprobación la confirma el usuario elegido.

Transiciones de la fase de tickets: desde `abierto` se puede pasar a `en_progreso` o `cerrado`; desde `en_progreso`, a `esperando_cliente` o `cerrado`; desde `esperando_cliente`, a `en_progreso` o `cerrado`. `cerrado` no cambia. Al cerrar se guarda `closed_at`. Cada alta deja un evento `creado` y cada cambio de estado un evento `cambio_estado`; todavía no hay endpoint para leer ese historial. `descripcion` admite como máximo 8000 caracteres.

Comentarios: `GET` y `POST /api/v1/tickets/{id}/comments`. Un cliente accede a los de sus tickets y a los que debe aprobar; un ticket ajeno responde 404. `mensaje` admite como máximo 4000 caracteres. Se puede comentar aunque el ticket esté cerrado. El comentario no se copia al historial. Asignación: `PATCH /api/v1/tickets/{id}/asignacion` con `asignado_a` de un técnico activo, o `null` para quitarla. Solo un técnico asigna. Un cliente o un técnico inactivo responden 409; un usuario que no existe, 404. Cada cambio real de asignación deja un evento `asignacion`.

El listado acepta `estado`, `prioridad`, `asignado_a`, `sin_asignar` y `q` (busca en el título; `%` y `_` son literales). Esos filtros se suman al del propietario: un cliente sigue sin ver tickets ajenos. `TicketRead` incluye `creador_nombre` y `asignado_nombre`. `CommentRead` incluye `autor_nombre`.

Prioridades: `baja`, `media`, `alta`, `urgente`.

`categoria` (máximo 80) y el `tipo` del historial (máximo 50) son texto, no enums. `detalle` puede ir vacío. El correo se persiste en minúsculas; la base rechaza otro formato.

Índices: `tickets(creado_por)`, `tickets(estado)`, `tickets(asignado_a)`. También `ticket_comments(ticket_id)` y `ticket_events(ticket_id)`.

Todo cambio de esquema se hace **con migración Alembic**. Nunca uses `Base.metadata.create_all()` fuera de tests.

## 7. Convenciones de backend

- Python con type hints en todo. Funciones de ruta `async` solo si usan I/O async real; no mezcles sesión síncrona dentro de funciones `async`.
- Una sola forma de acceder a la BD: sesión inyectada con `Depends(get_db)`. Sin sesiones globales.
- Esquemas Pydantic separados: `XCreate`, `XUpdate`, `XRead`. **Nunca** devuelvas modelos SQLAlchemy ni `password_hash` en una respuesta.
- Los routers usan `response_model` y códigos HTTP correctos (201 al crear, 404, 403, 409, 422).
- Configuración con `pydantic-settings` leyendo variables de entorno. Cero secretos en el código.
- Nombres: código en inglés o español, pero **consistente**. Usar el español del dominio (`ticket`, `tecnico`, `cliente`, `estado`) y términos técnicos en inglés. No mezclar sinónimos para lo mismo.
- Paginación en listados (`limit`/`offset`, máximo 100).
- Errores de negocio con excepciones propias manejadas en un handler global; no expongas trazas al cliente.
- Cada migración Alembic debe tener `upgrade` y `downgrade` funcionales y ser revisada antes de aplicarse.

## 8. Convenciones de frontend

- TypeScript estricto: prohibido `any` salvo justificación en comentario.
- Datos del servidor con TanStack Query; no guardes datos del servidor en estado global manual.
- Las rutas protegidas verifican sesión y rol; si el rol no corresponde, redirige. Esto es solo UX.
- Los tipos de las respuestas de la API viven en `src/types/` y deben coincidir con los esquemas Pydantic. Si cambias un esquema del backend, actualiza el tipo y avísame.
- Formularios con validación en cliente **y** manejo de los errores 422 del servidor.
- Componentes pequeños y reutilizables; sin lógica de negocio dentro de los componentes visuales.
- Interfaz en español. Textos visibles centralizados, no dispersos por el código.
- Accesibilidad básica: etiquetas en inputs, foco visible, navegación por teclado.

## 9. Seguridad (no negociable)

- Contraseñas con **Argon2** o bcrypt. Nunca en texto plano ni en logs.
- Autenticación con JWT de vida corta en cookie **HttpOnly + Secure + SameSite=Lax**, no en `localStorage`. Protección CSRF para métodos que modifican datos (cabecera personalizada o token).
- Rate limiting en `/auth/login` y bloqueo temporal tras intentos fallidos.
- Forzar cambio de contraseña en el primer inicio de sesión de cuentas creadas por un técnico.
- Validar y limitar toda entrada (longitudes máximas en Pydantic). Usar solo consultas parametrizadas del ORM; **prohibido SQL concatenado**.
- Adjuntos: solo JPEG, PNG y WebP, máximo 5 MB, 5 por ticket y 3 por comentario. Se guardan en el volumen `adjuntos` (`/data/adjuntos`), fuera de la web, con nombre generado. La descarga pasa por la API con el mismo permiso que el ticket. El tipo se decide por la firma del archivo. Hace falta `python-multipart` para recibir el formulario. `pg_dump` no incluye esas imágenes.
- Producción: sin modo debug, docs de la API (`/docs`) desactivadas o protegidas, CORS cerrado.
- Mensajes de error de login genéricos (no revelar si el email existe).
- Decisiones de esta fase: Argon2id (`argon2-cffi`) y JWT HS256 de 60 minutos en la cookie `access_token`. CSRF con cookie `csrf_token` y cabecera `X-CSRF-Token`. Cinco fallos por correo en 15 minutos bloquean 15 minutos; por IP el tope es 30 para no cerrar la oficina detrás de una sola salida. Contraseña de alta: mínimo 12 caracteres. El técnico creado por CLI no está obligado a cambiarla; las cuentas creadas por un técnico sí.

## 10. Docker y despliegue

- Servicios: `caddy`, `backend`, `frontend` (build), `db`. Hacia internet solo `caddy` expone 80/443. `db` publica `127.0.0.1:5432` para TablePlus en el propio servidor. No abrir 5432 en el firewall; desde otro equipo se usa un túnel SSH hacia ese localhost.
- Volumen `adjuntos` montado solo en `backend`, en `/data/adjuntos`. Caddy no lo ve. El proceso arranca como root el tiempo justo para crear esa carpeta y sigue como `appuser`.
- `db` con volumen nombrado (`pgdata`) y healthcheck; `backend` con `depends_on` por healthcheck.
- Migraciones: `alembic upgrade head` antes de arrancar el backend (comando de entrada o paso explícito, no a mano).
- Secretos solo en `.env` (fuera de git); mantén `.env.example` actualizado.
- Backups: `pg_dump` diario por cron, retención 7–14 días, copia fuera del servidor. Documenta el procedimiento de restauración.
- Contenedores con usuario no root cuando sea posible.
- Decisión de la fase 7: `backups/backup.sh` hace `pg_dump` en formato custom. Lo llama el cron del host, sin otro servicio. Se conservan 14 días (`BACKUP_RETENTION_DAYS`, solo de 7 a 14) en `backups/`. `BACKUP_OFFSITE_DIR` es la copia en otro disco o un montaje remoto; si falta, el script avisa. `backups/restore.sh` sustituye la base y exige `RESTORE_CONFIRM=si`. Backend, PostgreSQL y Caddy ya arrancan sin ser root; el contenedor del frontend solo construye la web y termina.

## 11. Tests (obligatorios)

Escribe tests junto con cada funcionalidad. Los de permisos son prioritarios y deben existir siempre:

- Un cliente **no** puede ver un ticket de otro cliente (404).
- Un cliente **no** puede cambiar estado ni cerrar tickets.
- Un cliente **no** puede crear usuarios ni listar usuarios.
- Un técnico puede ver y cerrar cualquier ticket y crear usuarios.
- Un usuario inactivo no puede iniciar sesión.
- Endpoints protegidos devuelven 401 sin sesión.

Usa una base de datos de test aislada, nunca la de desarrollo ni producción.

## 12. Cómo debes trabajar conmigo

1. **Una fase a la vez.** Orden cumplido: (1) estructura + Docker + BD, (2) modelos + migraciones, (3) auth y roles, (4) tickets, (5) comentarios y asignación, (6) frontend, (7) despliegue y backups, (8) aprobación opcional, (9) imágenes de tickets y comentarios en un volumen local. No empieces trabajo nuevo sin que yo lo confirme.
2. Antes de un cambio grande, explica brevemente el plan y los archivos que tocarás.
3. No cambies archivos que no tengan relación con la tarea. No refactorices "de paso".
4. No añadas dependencias nuevas sin justificarlas y sin mi aprobación.
5. Si algo es ambiguo, pregunta en vez de asumir.
6. Si no estás seguro de que una API o función existe en la versión fijada, dilo; **no inventes** funciones ni parámetros.
7. Al terminar una fase, indica cómo probarla (comandos exactos) y qué tests la cubren.
8. Mantén este archivo actualizado si cambia una decisión de arquitectura.

## 13. Fuera de alcance (no hacer)

- Microservicios, colas, Redis, GraphQL, WebSockets: no por ahora.
- Registro público de usuarios.
- Más de dos roles.
- Guardar tokens en `localStorage`.
- Lógica de permisos solo en el frontend.
