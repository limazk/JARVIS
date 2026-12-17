#!/usr/bin/env sh
set -eu
file="${1:?provide backup path}"
target="${2:?provide NEW empty database name}"
case "$target" in *[!a-zA-Z0-9_]*|'') exit 2;; esac
# createdb refuses an existing database. No existing data is dropped.
docker compose exec -T db createdb -U jarvis "$target"
docker compose exec -T db pg_restore -U jarvis -d "$target" --exit-on-error < "$file"
