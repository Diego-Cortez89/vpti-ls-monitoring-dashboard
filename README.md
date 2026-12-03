# VPTI LS Monitoring & Control Center (Phase 1-6)

Stack: React + TypeScript + Tailwind • FastAPI + SQLAlchemy • SQLite (lokal) / PostgreSQL (produksi) • Docker Compose + Nginx

## Menjalankan lokal (Windows PowerShell)
Backend (terminal 1):

    cd backend
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    uvicorn main:app --reload --host 0.0.0.0 --port 8000

Frontend (terminal 2):

    cd frontend
    npm install
    npm run dev

Buka http://localhost:5173 • Swagger: http://localhost:8000/docs

PENTING setelah upgrade dari Phase 2: skema database berubah. Hentikan backend dan hapus `backend\vpti_ls.db`, lalu jalankan lagi.

## Akun demo
admin/admin123 • supervisor/super123 • verifikator/verif123 • viewer/viewer123

## Tes otomatis
    cd backend
    pip install -r requirements-dev.txt
    pytest -v

## Produksi
Lihat docs/DEPLOYMENT.md, docs/SECURITY.md, docs/UAT.md.
