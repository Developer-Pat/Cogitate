#!/bin/bash
# Cogitate container entrypoint.
#
# Seeds and wires the one /state volume, then execs the container command
# (`./cogitate.sh serve` by default) so serve is PID 1 and its TERM trap drains
# both children.
#
# The wire list mirrors the state declarations in backend/app/core/config.py
# (Paths) — a new state path there has to be added here too:
#   - directory symlinks:  data/ agents/ backend/logs/ backend/data/ logs/ trash/
#   - file symlinks:       cogitate.db, checkpoints.db (+ their -wal/-shm)
#                          SQLite follows a symlinked database and creates its
#                          sidecars beside the target.
#   - .env:                created once in /state from .env.example.
# DATABASE_URL is NOT a state seam: pointing it at /state re-roots every Paths
# field, including the tracked read-only trees (wiki/, alembic/, templates/ …).

set -euo pipefail

APP_DIR="${COGITATE_APP_DIR:-/app}"
STATE_DIR="${COGITATE_STATE_DIR:-/state}"

STATE_DIRS=(
    data
    agents
    backend/logs
    backend/data
    logs
    trash
)

STATE_DBS=(
    cogitate.db
    cogitate.db-wal
    cogitate.db-shm
    checkpoints.db
    checkpoints.db-wal
    checkpoints.db-shm
)

mkdir -p "$STATE_DIR"

for dir in "${STATE_DIRS[@]}"; do
    mkdir -p "$STATE_DIR/$dir"
    # rm -rf on a symlink removes the link, never what it points at.
    rm -rf "${APP_DIR:?}/$dir"
    ln -s "$STATE_DIR/$dir" "$APP_DIR/$dir"
done

for db in "${STATE_DBS[@]}"; do
    [ -e "$STATE_DIR/$db" ] || : > "$STATE_DIR/$db"
    rm -f "$APP_DIR/$db"
    ln -s "$STATE_DIR/$db" "$APP_DIR/$db"
done

if [ ! -f "$STATE_DIR/.env" ]; then
    cp "$APP_DIR/.env.example" "$STATE_DIR/.env"
fi
ln -sfn "$STATE_DIR/.env" "$APP_DIR/.env"

cd "$APP_DIR"
exec "$@"
