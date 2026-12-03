# Keamanan & Checklist Pra-Produksi

## Sudah diterapkan
- Autentikasi JWT (8 jam), password PBKDF2-SHA256 200k iterasi + salt, kebijakan password (min. 8, huruf+angka).
- RBAC 4 role (admin, supervisor, verifikator, viewer) di sisi server pada setiap endpoint.
- Lockout login: 5 gagal / 5 menit per username (HTTP 429). Percobaan gagal masuk audit log beserta IP.
- Four-eyes: pemverifikasi akhir tidak boleh menyetujui penerbitan LS yang sama; pengaju revisi tidak boleh menyetujui revisinya sendiri.
- Audit trail: login, view, setiap aksi workflow, verifikasi dokumen, revisi, upload/download, ekspor, perubahan user.
- Riwayat tahap (`stage_history`) dan versi data (`ls_versions`) tidak dapat diubah lewat API.
- Upload: whitelist PDF/JPG/PNG, cek magic bytes, batas ukuran, nama file di disk diacak (UUID), unduh wajib login.
- Header keamanan (nosniff, X-Frame-Options, no-store untuk API), Swagger dimatikan di produksi, container backend non-root.
- Secret hanya dari environment; start produksi ditolak bila JWT_SECRET lemah.

## Wajib sebelum go-live
- [ ] `ENV=production`, JWT_SECRET acak, password DB kuat, `SEED_DEMO=0`
- [ ] Ganti password admin awal; nonaktifkan akun demo bila UAT memakai SEED_DEMO=1
- [ ] HTTPS aktif; hanya port 80/443 terbuka; port DB tidak dipublikasikan (sudah demikian di compose)
- [ ] Backup terjadwal + restore sudah diuji
- [ ] `CORS_ORIGINS` hanya domain aplikasi
- [ ] Scan dependensi: `pip install pip-audit && pip-audit -r backend/requirements.txt`, `npm audit` di frontend
- [ ] Pembatasan akses jaringan (VPN/LAN perusahaan) untuk aplikasi internal

## Keterbatasan yang perlu diketahui
- Lockout login disimpan di memori proses (reset saat restart; jalankan 1 worker backend, seperti konfigurasi default).
- Token JWT disimpan di localStorage browser dan tidak bisa dicabut sebelum kedaluwarsa (nonaktifkan user untuk memblokir akses).
- Belum ada antivirus scan untuk file unggahan dan belum ada MFA; pertimbangkan bila kebijakan perusahaan mengharuskan.
