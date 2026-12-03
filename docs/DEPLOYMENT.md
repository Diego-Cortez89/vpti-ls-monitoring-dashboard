# Deployment (Docker Compose + Nginx + PostgreSQL)

## Prasyarat
Docker Desktop (Windows 11, backend WSL2) atau Docker Engine di Ubuntu. Port 80 bebas.

## Langkah
1. `copy .env.example .env` (PowerShell) / `cp .env.example .env`, lalu isi semua nilai.
   - `JWT_SECRET`: wajib minimal 32 karakter acak. Aplikasi menolak start di produksi bila masih default.
   - `SEED_DEMO=1` hanya untuk UAT (akun/data demo). Produksi: `SEED_DEMO=0` + `INITIAL_ADMIN_PASSWORD`.
2. `docker compose up -d --build`
3. Cek: `docker compose ps` (semua `healthy`), buka `http://localhost`, dan `http://localhost/api/health`.
4. Login `admin` dengan password dari `INITIAL_ADMIN_PASSWORD`, lalu buat user lain di tab **Admin & Audit** dan ganti password admin.

## Operasional
| Tugas | Perintah |
|---|---|
| Log aplikasi | `docker compose logs -f backend` |
| Restart | `docker compose restart backend` |
| Update versi | `git pull` lalu `docker compose up -d --build` |
| Backup | `./scripts/backup.sh` (Linux/WSL) atau `.\scripts\backup.ps1` (PowerShell) |
| Restore | `./scripts/restore.sh backups/db_XXXX.sql.gz backups/uploads_XXXX.tgz` |

Jadwalkan backup harian: cron (`0 1 * * * cd /path/vpti-ls && ./scripts/backup.sh`) atau Windows Task Scheduler. Simpan salinan backup di media/server lain dan **uji restore minimal sekali** sebelum go-live.

## HTTPS
Letakkan sertifikat internal perusahaan, tambahkan blok `server { listen 443 ssl; ssl_certificate ...; ssl_certificate_key ...; }` di `frontend/nginx.conf`, mount sertifikat di service `web`, expose port 443, dan redirect 80 -> 443. Tanpa HTTPS, token login dan data berjalan tanpa enkripsi di jaringan.

## Catatan
- Skema dibuat otomatis saat start (`create_all`). Untuk perubahan skema setelah go-live, gunakan Alembic (migrasi) agar data tidak hilang.
- Zona waktu container: Asia/Jakarta. SLA dihitung jam kalender (bukan jam kerja).
- Lampiran tersimpan di volume `uploads`, database di volume `pgdata`; keduanya harus ikut di-backup.
