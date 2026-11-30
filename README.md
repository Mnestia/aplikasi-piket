# Sistem Penjadwalan Piket Kantor

Aplikasi Django untuk satu komputer admin Windows. Pada Tahap 1, halaman awal menampilkan [aturan piket](docs/aturan-piket.md) dengan daftar isi. Mesin jadwal, pengelolaan personel, penggantian petugas, dan ekspor PDF dijadwalkan untuk tahap berikutnya.

## Instalasi pertama

Gunakan PowerShell dari folder proyek. Instalasi ini diuji dengan Python 3.14.4 64-bit, Django 5.2.19, dan Google OR-Tools 9.15.6755. Siapkan koneksi internet untuk memasang dependensi. Setelah terpasang, aplikasi dan CSS dapat digunakan secara luring.

1. Buat virtual environment dengan Python 3.14 yang terpasang.

   ```powershell
   python3.14 -m venv .venv
   ```

   Jika menggunakan Python Launcher untuk Windows, perintah yang setara adalah `py -3.14 -m venv .venv`.

2. Pasang dependensi dan buat kunci rahasia khusus komputer ini.

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe .\scripts\siapkan_env.py
   ```

   Skrip membuat `.env` dengan `DJANGO_SECRET_KEY` acak. Menjalankan ulang skrip mempertahankan file yang sudah ada. [Contoh konfigurasi](.env.example) menunjukkan nama variabel. Jika sudah menyalin contoh kosong ke `.env`, buat kunci tanpa menimpa file lama dengan memindahkan contoh kosong itu, lalu jalankan ulang skrip.

3. Siapkan database SQLite dan jalankan pemeriksaan.

   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe -c "from ortools.sat.python import cp_model; print(cp_model.CpModel.__name__)"
   .\.venv\Scripts\python.exe manage.py test
   ```

   Impor yang berhasil menampilkan `CpModel`. File `db.sqlite3` terbentuk di folder proyek. Semua perintah di atas langsung memakai Python dalam `.venv` dan dapat dijalankan tanpa aktivasi.

## Menjalankan aplikasi

Setelah instalasi pertama, jalankan perintah berikut dari folder proyek.

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Buka [halaman awal di localhost](http://127.0.0.1:8000/). Pilih **Baca aturan piket** atau salah satu topik pada **Daftar isi**. Server memakai waktu Asia/Jakarta dan melayani aset lokal di alamat loopback. Tekan `Ctrl+C` pada terminal server untuk menghentikannya.

## Struktur proyek

| Lokasi | Kegunaan |
| --- | --- |
| `config/`, `manage.py` | Konfigurasi Django, alamat halaman, dan perintah pengelolaan |
| `personel/`, `penjadwalan/`, `laporan/` | Aplikasi per fungsi beserta direktori migration masing-masing |
| `docs/aturan-piket.md` | Sumber aturan yang juga ditampilkan langsung pada halaman awal |
| `templates/`, `static/` | Template HTML dan CSS lokal |
| `scripts/siapkan_env.py`, `.env.example` | Pembuatan dan contoh konfigurasi privat |
| `requirements.txt`, `tests/` | Versi dependensi instalasi Windows dan pengujian halaman awal |
| `AGENTS.md` | Instruksi pemeriksaan, commit, dan push setiap tahap |

## Penyimpanan lokal

Simpan unggahan di `media/`, ekspor PDF di `exports/`, dan cadangan database di `backups/`. Git mengabaikan direktori tersebut, `.env` beserta varian lokalnya, `.venv/`, serta database SQLite dan file pendampingnya. Simpan kredensial dan data personel asli hanya di komputer admin. Simpan kode sumber, migration, dokumentasi, serta perintah pembuat data demo fiktif pada tahap berikutnya di Git.
