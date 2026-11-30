#!/bin/sh
set -eu

if [ "$(id -u)" = "0" ]; then
    dir="${ATTACHMENTS_DIR:-/data/adjuntos}"
    mkdir -p "$dir"
    chown appuser:appuser "$dir"
    exec runuser --user appuser -- "$0" "$@"
fi

if [ "${1:-}" = "pytest" ] || [ "${1:-}" = "ruff" ] || [ "${1:-}" = "black" ]; then
    exec "$@"
fi

alembic upgrade head
exec "$@"
