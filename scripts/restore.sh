#!/usr/bin/env bash
# Restore: ./scripts/restore.sh backups/db_XXXX.sql.gz [backups/uploads_XXXX.tgz]
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
[ -f "${1:-}" ] || { echo "Pakai: $0 <db.sql.gz> [uploads.tgz]"; exit 1; }
read -rp "Ini MENIMPA database saat ini. Ketik YA untuk lanjut: " ok; [ "$ok" = "YA" ] || exit 1
docker compose stop backend web
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE IF EXISTS $POSTGRES_DB;" -c "CREATE DATABASE $POSTGRES_DB;"
gunzip -c "$1" | docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
docker compose start backend
if [ -f "${2:-}" ]; then docker compose exec -T backend tar xzf - -C /data/uploads < "$2"; fi
docker compose start web
echo "Restore selesai."
