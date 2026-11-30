#!/bin/sh
set -eu

if [ "${1:-}" = "pytest" ] || [ "${1:-}" = "ruff" ] || [ "${1:-}" = "black" ]; then
    exec "$@"
fi

alembic upgrade head
exec "$@"
