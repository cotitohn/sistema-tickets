#!/bin/sh
# Sustituye la base actual por un dump de backups/backup.sh.
# Exige confirmación para no borrar los tickets por accidente.
set -eu

if [ "$#" -ne 1 ]; then
  echo "Uso: RESTORE_CONFIRM=si sh backups/restore.sh backups/tickets-FECHA.dump" >&2
  exit 1
fi

if [ "${RESTORE_CONFIRM:-}" != "si" ]; then
  echo "Esto reemplaza los datos actuales. Vuelve a lanzarlo con RESTORE_CONFIRM=si." >&2
  exit 1
fi

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
cd "$ROOT"
DUMP=$1

if [ ! -f "$DUMP" ]; then
  echo "No existe el archivo de copia: $DUMP" >&2
  exit 1
fi

case "$DUMP" in
  *.dump) ;;
  *)
    echo "El archivo tiene que ser un dump de pg_dump en formato custom (.dump)." >&2
    exit 1
    ;;
esac

cleanup() {
  docker compose exec -T db rm -f /tmp/restore.dump || true
  docker compose up -d backend caddy || true
}
trap cleanup EXIT

docker compose stop backend caddy
docker compose cp "$DUMP" db:/tmp/restore.dump
if ! docker compose exec -T db sh -c "pg_restore -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" --clean --if-exists --no-owner --exit-on-error --single-transaction /tmp/restore.dump"; then
  echo "La restauración falló. Si el error fue dentro de la transacción, la base sigue como estaba." >&2
  exit 1
fi
