# Sistema de tickets IT

Monolito modular para soporte interno. Esta carpeta es la **fase 1**: estructura, Docker, PostgreSQL y un chequeo de salud. No hay usuarios ni tickets todavía.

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
docker compose run --rm --no-deps backend ruff check app tests
docker compose run --rm --no-deps backend black --check app tests
docker compose run --rm --no-deps --entrypoint npm frontend test
```

## Versiones fijadas

El frontend usa TypeScript **6.0.3**, no 7.0.2: `typescript-eslint` 8.74.0 solo acepta TypeScript `<6.1.0`. El resto de versiones está en `backend/requirements.txt`, `frontend/package.json` y `docker-compose.yml`.

No hay `package-lock.json` porque en esta máquina no está Node. La imagen hace `npm install` con esas versiones exactas. Cuando haya Node, genera el lock y se puede pasar el Dockerfile a `npm ci`.

## Siguiente fase

Modelos y la primera migración Alembic. El punto de partida es `backend/app/models/` y `backend/alembic/versions/`. No se avanza sin confirmación.
