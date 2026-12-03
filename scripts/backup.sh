#!/usr/bin/env bash
# Backup database + lampiran. Jalankan dari folder proyek: ./scripts/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
STAMP=$(date +%Y%m%d_%H%M%S)
mkdir -p backups
docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "backups/db_$STAMP.sql.gz"
docker compose exec -T backend tar czf - -C /data/uploads . > "backups/uploads_$STAMP.tgz"
find backups -type f -mtime +14 -delete   # retensi 14 hari
echo "Backup selesai: backups/db_$STAMP.sql.gz, backups/uploads_$STAMP.tgz"
