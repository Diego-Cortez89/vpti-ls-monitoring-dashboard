import os

ENV = os.getenv("ENV", "development")  # development | production

DEFAULT_SECRET = "ganti-secret-ini-di-produksi"

# Ambil JWT secret langsung dari environment variable 'JWT_SECRET'
# Jika tidak ada, gunakan DEFAULT_SECRET
JWT_SECRET = os.getenv("JWT_SECRET", DEFAULT_SECRET)

# Validasi Keamanan: Di mode production, JWT_SECRET wajib diisi dan tidak boleh pakai default
if ENV == "production":
    if not JWT_SECRET or JWT_SECRET == DEFAULT_SECRET:
        raise RuntimeError(
            "Keamanan Produksi: Variabel lingkungan 'JWT_SECRET' wajib diatur dengan nilai yang kuat dan unik!"
        )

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