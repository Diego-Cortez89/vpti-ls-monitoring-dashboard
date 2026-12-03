# Skenario UAT

Siapkan dengan `SEED_DEMO=1`. Akun: admin/admin123, supervisor/super123, verifikator/verif123, viewer/viewer123.

| # | Skenario | Langkah | Hasil yang diharapkan | Lulus |
|---|---|---|---|---|
| 1 | Login | Login benar dan salah | Salah: pesan error; 5x salah: terkunci 5 menit | ☐ |
| 2 | Hak akses viewer | Login viewer, buka LS | Tidak ada tombol aksi/upload/revisi; tab Admin tidak tampil | ☐ |
| 3 | Verifikasi dokumen | verifikator: LS tahap Pengajuan → Mulai verifikasi; tolak 1 dokumen tanpa alasan | Penolakan butuh alasan; "Selesaikan" ditolak sampai semua Valid | ☐ |
| 4 | Pemeriksaan fisik | Isi hasil + catatan; coba "Tidak Sesuai" | Sesuai: lanjut; Tidak Sesuai: tetap di tahap, supervisor dapat notifikasi | ☐ |
| 5 | Laporan lapangan & bukti | Kirim laporan, unggah PDF/JPG; coba file .exe | .exe ditolak; PDF/JPG tersimpan dan bisa diunduh | ☐ |
| 6 | Verifikasi final | Ajukan approval | LS ke "Menunggu Approval", supervisor dapat notifikasi | ☐ |
| 7 | Four-eyes penerbitan | Verifikator yang sama / supervisor yang melakukan final-verify mencoba menyetujui | Ditolak (403); user lain berwenang bisa menyetujui → Terbit | ☐ |
| 8 | Revisi data | Ajukan revisi berat; supervisor setujui | LS ke tahap semula, nilai berubah, versi +1, tercatat di Versi data | ☐ |
| 9 | Revisi ditolak | Tolak tanpa alasan, lalu dengan alasan | Alasan wajib; nilai tidak berubah, LS kembali ke tahap semula | ☐ |
| 10 | SLA | Buka tab SLA | Ada LS Hampir/Lewat; notifikasi SLA muncul tanpa duplikat setelah Scan | ☐ |
| 11 | Laporan | Ekspor Excel dan PDF dengan filter tahap/tanggal | File terbuka, jumlah baris sesuai filter | ☐ |
| 12 | Audit | Supervisor/admin buka Audit log | Semua aksi di atas tercatat dengan user & waktu | ☐ |
| 13 | Multi-device | Buka di HP, tablet, desktop | Tabel ↔ kartu otomatis; modal detail dapat dipakai di HP | ☐ |
| 14 | Backup/restore | Jalankan backup, hapus 1 LS di DB uji, restore | Data kembali seperti saat backup | ☐ |
