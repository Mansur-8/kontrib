# Aplikasi Kontributor

Aplikasi web berbasis Flask + SQLite untuk mengelola data kontributor, wartawan, opini, iklan, listing, dan kirim, termasuk cetak laporan harian.

## Menjalankan
1. Buat virtualenv (opsional) dan install dependencies:
```
pip install -r requirements.txt
```
2. Jalankan server:
```
python app.py
```
Akses di http://localhost:5000

## Catatan
- Header: Arial, putih, background merah, posisi center, logo kiri atas.
- Cetak: A4 landscape. Klik tombol Print pada halaman Kontributor.
- Field mengikuti spesifikasi, termasuk batas panjang karakter.
