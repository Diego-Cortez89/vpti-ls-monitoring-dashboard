import os
from vault_client import get_secret

ENV = os.getenv("ENV", "development")  # development | production
if ENV == "production" and not os.getenv("VAULT_ADDR"):
    raise RuntimeError("Produksi: VAULT_ADDR wajib diisi, secret tidak boleh dibaca dari environment biasa")

import os
from vault_client import get_secret

ENV = os.getenv("ENV", "development")

if ENV == "production" and not os.getenv("VAULT_ADDR"):
    raise RuntimeError(
        "Production wajib menggunakan VAULT_ADDR"
    )

DEFAULT_SECRET = "ganti-secret-ini-di-produksi"

JWT_SECRET = get_secret("jwt_secret", DEFAULT_SECRET)

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173"
    ).split(",")
    if o.strip()
]

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "5"))
SLA_SCAN_SECONDS = int(os.getenv("SLA_SCAN_SECONDS", "300"))

SEED_DEMO = os.getenv("SEED_DEMO", "1") == "1"


ENABLE_DOCS = os.getenv(
    "ENABLE_DOCS",
    "1" if ENV != "production" else "0"
) == "1"

SLA_HOURS = {
    "Pengajuan": 4,
    "Verifikasi Dokumen": 24,
    "Verifikasi Fisik": 24,
    "Laporan Lapangan": 24,
    "Verifikasi Final": 12,
    "Revisi": 24,
    "Menunggu Approval": 12,
}
