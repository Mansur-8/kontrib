# Dokumentasi Perbaikan Aplikasi Kontributor

## Ringkasan Perubahan

Berikut adalah perbaikan yang telah dilakukan pada aplikasi:

### 1. ✅ Menu Beranda - Tampilan Lebih Menarik
**Perubahan:**
- Menambahkan header "Selamat Datang" dengan deskripsi sistem
- Mengubah layout dari 2 kolom menjadi 3 kolom yang lebih seimbang
- Menambahkan ikon SVG untuk setiap menu
- Menambahkan deskripsi singkat untuk setiap menu
- Menambahkan efek hover dengan animasi (card naik dan shadow membesar)
- Menggunakan warna berbeda untuk setiap menu (merah, biru, ungu, hijau, kuning, indigo, pink)

**File yang diubah:**
- `templates/index.html` - Layout dan konten homepage
- `static/style.css` - Style untuk menu cards dengan efek hover

---

### 2. ✅ Menu Kontributor - Form Tidak Clear & Input Text Wartawan
**Perubahan:**
- **Edisi, Tanggal, Halaman tetap tersimpan** setelah klik Simpan (tidak di-clear)
- **Isi Berita dan Nama Wartawan di-clear** setelah Simpan (untuk input baru)
- **Nama Wartawan diubah dari dropdown menjadi input text biasa**
- Perubahan database: `wartawan_id` (foreign key) → `wartawan_nama` (text field)

**File yang diubah:**
- `app.py` - Route `/kontributor` dengan logika form values
- `templates/kontributor.html` - Input text untuk wartawan
- Database schema untuk tabel `kontributor`

**Migrasi Database:**
Jalankan script migrasi untuk update database yang sudah ada:
```bash
python migrate_db.py
```

---

### 3. ✅ Tombol Print untuk Menu Opini, Iklan, Listing, Kirim
**Perubahan:**
- Menambahkan tombol "Print" di setiap halaman
- Tombol membuka halaman print di tab baru
- Halaman print memiliki tombol print browser
- Layout print dioptimalkan untuk cetak

**File yang ditambahkan:**
- `templates/print_opini.html` - Halaman print untuk Opini
- `templates/print_iklan.html` - Halaman print untuk Iklan
- `templates/print_listing.html` - Halaman print untuk Listing
- `templates/print_kirim.html` - Halaman print untuk Kirim

**File yang diubah:**
- `app.py` - Menambahkan routes: `/opini/print`, `/iklan/print`, `/listing/print`, `/kirim/print`
- `templates/opini.html` - Tombol print
- `templates/iklan.html` - Tombol print
- `templates/listing.html` - Tombol print
- `templates/kirim.html` - Tombol print

---

### 4. ✅ Menu Rekap - Penataan Lebih Rapi
**Perubahan:**
- **Summary Cards di bagian atas** dengan 3 metrik utama:
  - Total Wartawan (dengan breakdown Laki-laki/Perempuan)
  - Total Honor (akumulasi semua honor)
  - Kontribusi Aktif (jumlah wartawan yang berkontribusi)
- **Tabel detail di bawah** dalam 2 kolom:
  - Honor Berita per Wartawan (dengan scrollable table)
  - Rata-rata Waktu Pengiriman (dengan scrollable table)
- Menggunakan gradient background untuk setiap card
- Menambahkan ikon untuk setiap section
- Tabel dengan header berwarna dan scrollable

**File yang diubah:**
- `templates/rekap.html` - Layout dan struktur baru
- `app.py` - Route `/rekap` disesuaikan dengan schema baru

---

## Cara Menjalankan Aplikasi

### Langkah 1: Migrasi Database (PENTING!)
Jika Anda memiliki data lama, jalankan migrasi terlebih dahulu:
```bash
python migrate_db.py
```

### Langkah 2: Jalankan Aplikasi
```bash
python app.py
```

### Langkah 3: Akses di Browser
Buka browser dan akses: `http://localhost:5000`

---

## Catatan Teknis

### Perubahan Database Schema
**Tabel `kontributor` - SEBELUM:**
```sql
CREATE TABLE kontributor (
    id INTEGER PRIMARY KEY,
    edisi TEXT,
    tanggal TEXT,
    halaman TEXT,
    kode TEXT,
    isi TEXT,
    wartawan_id INTEGER,  -- Foreign key ke tabel wartawan
    FOREIGN KEY (wartawan_id) REFERENCES wartawan(id)
);
```

**Tabel `kontributor` - SESUDAH:**
```sql
CREATE TABLE kontributor (
    id INTEGER PRIMARY KEY,
    edisi TEXT,
    tanggal TEXT,
    halaman TEXT,
    kode TEXT,
    isi TEXT,
    wartawan_nama TEXT  -- Langsung menyimpan nama wartawan
);
```

### Keuntungan Perubahan:
1. **Lebih fleksibel** - Bisa input nama wartawan baru tanpa harus tambah di tabel wartawan dulu
2. **Lebih cepat** - Tidak perlu JOIN untuk menampilkan nama wartawan
3. **Lebih sederhana** - User langsung ketik nama, tidak perlu pilih dari dropdown

---

## Fitur Baru

### 1. Homepage dengan Ikon & Deskripsi
Setiap menu sekarang memiliki:
- Ikon visual yang menarik
- Warna khas untuk identifikasi cepat
- Deskripsi singkat fungsi menu
- Animasi hover yang smooth

### 2. Form Kontributor yang Lebih Efisien
- Edisi, Tanggal, Halaman tetap tersimpan untuk input berita berikutnya
- Hanya Isi Berita dan Nama Wartawan yang di-clear
- Nama Wartawan bisa diketik langsung (lebih cepat)

### 3. Tombol Print di Semua Menu Data
- Print Opini (dengan filter tanggal)
- Print Iklan
- Print Listing
- Print Kirim
- Layout print sudah dioptimalkan

### 4. Dashboard Rekap yang Informatif
- Summary cards dengan metrik penting
- Visualisasi data yang lebih jelas
- Tabel scrollable untuk data banyak
- Warna-warna yang membedakan setiap section

---

## Troubleshooting

### Error: "no such column: wartawan_nama"
**Solusi:** Jalankan migrasi database:
```bash
python migrate_db.py
```

### Data lama hilang setelah migrasi
**Solusi:** Migrasi script sudah dirancang untuk mempertahankan semua data. Jika ada masalah, restore backup database Anda.

### Tombol print tidak muncul
**Solusi:** Refresh browser dengan Ctrl+F5 untuk clear cache.

---

## Backup Database
Sebelum menjalankan migrasi, disarankan untuk backup database:
```bash
copy app.db app.db.backup
```

---

**Tanggal Update:** 3 November 2025
**Versi:** 2.0
