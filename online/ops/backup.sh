#!/usr/bin/env sh
set -eu
umask 077
file="${1:?provide new backup path}"
set -C
docker compose exec -T db pg_dump -U jarvis -d jarvis -Fc > "$file"
