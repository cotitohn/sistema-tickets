#!/bin/sh
# Copia diaria de PostgreSQL. La lanza el cron del servidor, no un servicio extra.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
cd "$ROOT"

read_env() {
  key=$1
  file=$2
  if [ ! -f "$file" ]; then
    return 0
  fi
  grep -E "^${key}=" "$file" | tail -n 1 | cut -d= -f2- | tr -d '\r' || true
}

if [ -z "${BACKUP_RETENTION_DAYS+x}" ]; then
  BACKUP_RETENTION_DAYS=$(read_env BACKUP_RETENTION_DAYS .env || true)
fi
if [ -z "${BACKUP_OFFSITE_DIR+x}" ]; then
  BACKUP_OFFSITE_DIR=$(read_env BACKUP_OFFSITE_DIR .env || true)
fi
BACKUP_RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-14}

case "$BACKUP_RETENTION_DAYS" in
  7|8|9|10|11|12|13|14) ;;
  *)
    echo "BACKUP_RETENTION_DAYS debe estar entre 7 y 14." >&2
    exit 1
    ;;
esac

mkdir -p "$ROOT/backups"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
NAME="tickets-$STAMP.dump"
TMP="/tmp/$NAME"
OUT="$ROOT/backups/$NAME"

docker compose exec -T db sh -c "pg_dump -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" --format=custom --file=$TMP"
docker compose cp "db:$TMP" "$OUT"
docker compose exec -T db rm -f "$TMP"

# +N borra lo que tenga más de N días completos. Con 14 se conservan 14 días.
find "$ROOT/backups" -type f -name 'tickets-*.dump' -mtime +"$BACKUP_RETENTION_DAYS" -exec rm -f {} +

if [ -n "$BACKUP_OFFSITE_DIR" ]; then
  mkdir -p "$BACKUP_OFFSITE_DIR"
  cp "$OUT" "$BACKUP_OFFSITE_DIR/$NAME"
  find "$BACKUP_OFFSITE_DIR" -type f -name 'tickets-*.dump' -mtime +"$BACKUP_RETENTION_DAYS" -exec rm -f {} +
  echo "Copia fuera del servidor: $BACKUP_OFFSITE_DIR/$NAME"
else
  echo "La copia quedó solo en este servidor. Define BACKUP_OFFSITE_DIR para sacarla del disco." >&2
fi

echo "Copia escrita: $OUT"
