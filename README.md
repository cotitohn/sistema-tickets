# Sistema de tickets IT

Monolito modular para soporte interno. Hay estructura, modelos, autenticación con roles, la API de tickets, la pantalla de soporte y el procedimiento de copias.

Las reglas del proyecto están en [AGENTS.md](AGENTS.md).

## Arranque

Hace falta Docker Desktop (Compose v2). En esta máquina todavía no está en el PATH; el instalador está en Descargas.

```powershell
Copy-Item .env.example .env
docker compose up --build
```

- Sitio: http://localhost
- Salud: http://localhost/api/health → `{"status":"ok"}`

Solo Caddy publica los puertos 80 y 443. PostgreSQL queda en la red `data`.

Cambia `POSTGRES_PASSWORD` y `DATABASE_URL` en `.env` antes de publicar el servidor. `.env` no se commitea.

En producción, `SITE_ADDRESS` pasa de `http://localhost` al dominio (sin esquema) para que Caddy pida el certificado.

## Pruebas

```powershell
docker compose run --rm --no-deps backend pytest
docker compose run --rm --no-deps backend ruff check app tests alembic/versions
docker compose run --rm --no-deps backend black --check app tests alembic/versions
docker compose run --rm --no-deps --entrypoint npm frontend test
```

## Versiones fijadas

El frontend usa TypeScript **6.0.3**, no 7.0.2: `typescript-eslint` 8.74.0 solo acepta TypeScript `<6.1.0`. El resto de versiones está en `backend/requirements.txt`, `frontend/package.json` y `docker-compose.yml`.

No hay `package-lock.json` porque en esta máquina no está Node. La imagen hace `npm install` con esas versiones exactas. Cuando haya Node, genera el lock y se puede pasar el Dockerfile a `npm ci`.

## Primer técnico

No hay registro público. Con el backend y la base en marcha:

```powershell
docker compose run --rm backend python -m app.cli create-tecnico --nombre "Ada Lovelace" --email ada@example.com --password "clave-segura-12"
```

Esa cuenta no obliga a cambiar la contraseña. Las que cree un técnico desde `POST /api/v1/users` sí. Antes de entrar hay que pedir `GET /api/v1/auth/csrf` y enviar esa clave en la cabecera `X-CSRF-Token`. El acceso queda en la cookie `access_token`.

Agrega `JWT_SECRET` al `.env` (está en `.env.example`) antes del próximo arranque. Sin esa variable el backend no inicia.

## Tickets

Con sesión y la contraseña ya cambiada:

- `POST /api/v1/tickets` crea un ticket en estado `abierto`.
- `GET /api/v1/tickets` y `GET /api/v1/tickets/{id}`: un cliente ve los que creó y aquellos en los que es quien aprueba. Un ticket ajeno responde 404.
- `PATCH /api/v1/tickets/{id}` con `{"estado": "..."}` lo usa solo un técnico.
- `POST /api/v1/tickets/{id}/aprobacion` lo usa un técnico con el ticket abierto. Elige un usuario activo, un título y una descripción. El ticket pasa a `pendiente_aprobacion` y se intenta avisar por correo a esa persona y a quien lo abrió. Sin `SMTP_HOST` la solicitud queda en el panel.
- `POST /api/v1/tickets/{id}/aprobar` lo usa solo la persona elegida. El ticket pasa a `aprobado` y, desde ahí, el técnico puede ponerlo en progreso. Esa persona ve el ticket aunque no lo haya creado.
- `GET` y `POST /api/v1/tickets/{id}/comments` agregan comentarios. Un cliente solo entra a los de sus tickets.
- `POST /api/v1/tickets/{id}/attachments` guarda una imagen JPEG, PNG o WebP del ticket, o de un comentario si se envía `comment_id`. El archivo vive en un volumen del backend, con nombre generado. `GET` lista y descarga con el mismo permiso que el ticket.
- `PATCH /api/v1/tickets/{id}/asignacion` con `{"asignado_a": id}` o `null` lo usa solo un técnico. El destino tiene que ser un técnico activo.
- El listado también acepta `estado`, `prioridad`, `asignado_a`, `sin_asignar` y `q`.

La interfaz está en http://localhost. El primer técnico entra con la cuenta creada por el comando de arriba.

La migración se aplica sola al arrancar el backend (`alembic upgrade head`). El `pytest` de arriba omite los permisos de autenticación si `DATABASE_URL` no apunta a una base llamada `tickets_test`.

## Publicar el servidor

En el servidor propio, con Docker y los puertos 80 y 443 abiertos hacia fuera. PostgreSQL queda en `127.0.0.1:5432` de ese servidor; no abras el 5432 en el firewall. Desde otro equipo, TablePlus entra por túnel SSH a ese `localhost`.

1. Copia `.env.example` a `.env`.
2. Pon una contraseña real en `POSTGRES_PASSWORD` y la misma en `DATABASE_URL`.
3. Genera `JWT_SECRET` con al menos 32 caracteres.
4. Cambia `SITE_ADDRESS` al dominio, sin `http://` (por ejemplo `tickets.ejemplo.com`), para que Caddy pida el certificado.
5. Pon `COOKIE_SECURE=true` y deja `APP_ENV=production` para ocultar `/docs`.
6. Arranca: `docker compose up -d --build`.
7. Crea el primer técnico con el comando de arriba.
8. Programa la copia diaria como se indica abajo.

Para actualizar el código ya publicado:

```sh
git pull
docker compose up -d --build
```

## Copias y restauración

Cada noche el cron del servidor ejecuta `backups/backup.sh`. El script hace `pg_dump` en formato custom, guarda `backups/tickets-FECHA.dump` y borra las copias de más de 14 días (`BACKUP_RETENTION_DAYS`, entre 7 y 14). Esas variables pueden vivir en `.env`.

La carpeta `backups/` está en el mismo disco que el sistema. Para que un fallo de ese disco no se lleve también las copias, `BACKUP_OFFSITE_DIR` tiene que ser otro disco o un montaje remoto. Sin esa variable el script avisa y deja la copia solo en el servidor.

Ejemplo de cron, todos los días a las 02:15:

```cron
15 2 * * * cd /opt/sistema-tickets && sh backups/backup.sh >> /var/log/tickets-backup.log 2>&1
```

El usuario de esa línea tiene que poder usar Docker. Los archivos `*.dump` no se commitean.

Para volver a una copia, con el stack en marcha, esto detiene el sitio, sustituye la base y lo levanta otra vez:

```sh
RESTORE_CONFIRM=si sh backups/restore.sh backups/tickets-20261130T021500Z.dump
```

Sin `RESTORE_CONFIRM=si` no toca nada. Si la restauración falla dentro de su transacción, la base queda como estaba y el script vuelve a levantar backend y Caddy.
