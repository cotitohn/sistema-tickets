# Sistema de tickets IT

Monolito modular para soporte interno. Hay estructura, modelos, autenticación con roles, la API de tickets y la pantalla de soporte.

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
- `GET /api/v1/tickets` y `GET /api/v1/tickets/{id}`: un cliente solo ve los suyos; un ticket ajeno responde 404.
- `PATCH /api/v1/tickets/{id}` con `{"estado": "..."}` lo usa solo un técnico.
- `GET` y `POST /api/v1/tickets/{id}/comments` agregan comentarios. Un cliente solo entra a los de sus tickets.
- `PATCH /api/v1/tickets/{id}/asignacion` con `{"asignado_a": id}` o `null` lo usa solo un técnico. El destino tiene que ser un técnico activo.
- El listado también acepta `estado`, `prioridad`, `asignado_a`, `sin_asignar` y `q`.

La interfaz está en http://localhost. El primer técnico entra con la cuenta creada por el comando de arriba.

## Siguiente fase

Despliegue y backups. No se avanza sin confirmación.

La migración se aplica sola al arrancar el backend (`alembic upgrade head`). El `pytest` de arriba omite los permisos de autenticación si `DATABASE_URL` no apunta a una base llamada `tickets_test`.
