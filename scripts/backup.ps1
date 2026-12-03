# Backup untuk Windows PowerShell (Docker Desktop). Jalankan dari folder proyek: .\scripts\backup.ps1
$ErrorActionPreference = "Stop"
Get-Content .env | Where-Object { $_ -match '^\s*[^#].*=' } | ForEach-Object {
  $k, $v = $_ -split '=', 2; Set-Item -Path "env:$($k.Trim())" -Value $v.Trim() }
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
New-Item -ItemType Directory -Force backups | Out-Null
docker compose exec -T db pg_dump -U $env:POSTGRES_USER -f /tmp/dump.sql $env:POSTGRES_DB
docker compose cp db:/tmp/dump.sql "backups/db_$stamp.sql"
docker compose cp backend:/data/uploads "backups/uploads_$stamp"
Get-ChildItem backups | Where-Object LastWriteTime -lt (Get-Date).AddDays(-14) | Remove-Item -Recurse -Force
Write-Host "Backup selesai: backups/db_$stamp.sql"
