# Sistem Penjadwalan Piket Kantor

Aplikasi Django untuk satu komputer admin Windows. Beranda menyajikan [aturan piket](docs/aturan-piket.md). Pada Tahap 2, admin dapat mengelola personel, pangkat/golongan, dan periode ketidakhadiran serta memeriksa ketersediaan per shift.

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

Buka [halaman awal di localhost](http://127.0.0.1:8000/). Server memakai waktu Asia/Jakarta dan melayani aset lokal di alamat loopback. Tekan `Ctrl+C` pada terminal server untuk menghentikannya.

## Akun admin dan halaman operator

**Masuk di komputer admin.** Buka [halaman login](http://127.0.0.1:8000/admin/login/?next=/personel/), masukkan nama pengguna `Admin` (huruf A besar) dan kata sandi lokal yang telah ditetapkan. Setelah masuk, daftar personel akan terbuka. Akun ini tersimpan di database SQLite komputer admin.

Untuk memperbarui instalasi Tahap 1, hentikan server sebelumnya, jalankan migration, lalu nyalakan kembali server. Jalankan `createsuperuser` sekali jika belum memiliki akun admin. Isi nama pengguna dan kata sandi sendiri pada prompt PowerShell.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Pilih menu dari beranda. Django akan meminta login saat pertama kali membuka halaman operator. Akun staf aktif dapat mengelola ketiga daftar. Gunakan akun superuser lokal untuk mengakses seluruh pengaturan.

| Halaman | Cara menggunakan |
| --- | --- |
| [Personel](http://127.0.0.1:8000/personel/) | Tambah personel, cari nama atau NIP/NRP, dan saring status. Pilih nama untuk mengubah data, mencatat tanggal pindah, atau memeriksa shift pada tanggal tertentu. |
| [Pangkat](http://127.0.0.1:8000/pangkat/) | Tambah pangkat sebelum menambahkan personel pertama. Pilih pangkat untuk mengubah kelompok, nama, atau tingkat. Angka lebih besar berarti tingkat lebih tinggi. |
| [Ketidakhadiran](http://127.0.0.1:8000/ketidakhadiran/) | Catat cuti, dinas luar, pendidikan, atau BP. Pilih periode untuk mengubah catatan. |
| [Pengaturan](http://127.0.0.1:8000/admin/) | Kelola hari libur, judul dokumen, jabatan pengesah, dan jam serah terima. Nilai awal serah terima adalah 08.00 WIB. |

**Status personel** pada daftar berlaku pada waktu WIB yang ditampilkan. Pemeriksaan di halaman edit personel mencakup seluruh shift dari jam serah terima sampai jam yang sama keesokan harinya. Pindah tugas berlaku sejak pukul 00.00 WIB pada tanggal efektif. Personel tetap tersimpan beserta riwayat ketidakhadirannya.

**Periode sehari penuh** mencakup tanggal pertama dan tanggal terakhir. Misalnya, cuti tanggal 7–9 Desember berakhir tanggal 10 Desember pukul 00.00 WIB. Untuk mencatat **kepulangan dari BP**, buka catatan BP terbuka dan isi waktu selesai. Jika BP awalnya sehari penuh dan personel kembali pada jam tertentu, kosongkan centang **Sehari penuh**, periksa waktu mulai, lalu isi waktu kembali. Setelah menyimpan, buka nama personel dan pilih **Periksa shift**. Kepulangan tepat saat serah terima membolehkan penugasan sejak saat itu jika personel memenuhi syarat lainnya.

## Data demo Desember 2026

Jalankan dari PowerShell di folder proyek setelah migration.

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo
```

Demo berisi 36 personel buatan bernama **Petugas Simulasi 01–36** dengan identitas **000SIM001–000SIM036**. Nomor 01–32 menjadi kelompok simulasi utama, 33–34 contoh BP, dan 35–36 contoh pindah tugas. Enam pangkat memiliki tingkat berbeda. **Urutan tingkat lintas TNI/PNS pada data demo hanya untuk simulasi.**

| Personel | Contoh periode (WIB) |
| --- | --- |
| 01 | Cuti sehari penuh 7–9 Desember, kembali 10 Desember pukul 00.00. |
| 02 | Dinas luar 12 Desember pukul 13.00 sampai 13 Desember pukul 08.00. Coba periksa shift 12 dan 13 Desember untuk melihat perbedaannya. |
| 03 | Pendidikan sehari penuh 14–18 Desember, kembali 19 Desember pukul 00.00. |
| 33 dan 34 | BP 33 terbuka sejak 30 November pukul 08.00. BP 34 mulai 25 November pukul 08.00 dan selesai 1 Januari 2027 pukul 08.00. |
| 35 dan 36 | Pindah tugas efektif masing-masing 15 November dan 1 Desember 2026. |

Command mengenali setiap baris melalui kode demo tetap dan hanya menambahkan baris yang belum ada. Nama, NIP/NRP, tingkat pangkat, atau waktu kembali yang sudah diedit tetap tersimpan saat command diulang. Jika NIP/NRP atau nama pangkat dalam kelompok yang sama berbenturan dengan data lokal lain, transaksi dibatalkan dan penyebabnya dilaporkan.

## Acuan untuk Tahap 3

Gunakan `personel.ketersediaan.tersedia_untuk_shift(personel, mulai, selesai)` untuk memeriksa kandidat. Masukkan dua `datetime` berzona waktu dengan akhir sesudah awal. Fungsi mengembalikan boolean dan menolak rentang tidak valid dengan `ValueError`. Jika ketidakhadiran atau pindah tugas mulai tepat saat shift berakhir, shift itu masih dapat dijalani.

Pangkat pada personel merujuk ke data master yang dapat diedit. Saat pengesahan diimplementasikan, simpan hasil `personel.pangkat.snapshot()` sebagai salinan nilai pada masing-masing baris petugas versi jadwal yang disahkan, misalnya dalam `JSONField`. Salinan memuat nama pangkat, kelompok, dan tingkat saat pengesahan. Cetakan dan riwayat versi tersebut harus membaca salinan itu. Revisi yang disahkan memiliki salinannya sendiri.

## Struktur proyek

| Lokasi | Kegunaan |
| --- | --- |
| `config/`, `manage.py` | Konfigurasi Django, alamat halaman, dan perintah pengelolaan |
| `personel/`, `penjadwalan/`, `laporan/` | Aplikasi per fungsi beserta direktori migration masing-masing |
| `docs/aturan-piket.md` | Sumber aturan yang juga ditampilkan langsung pada halaman awal |
| `templates/`, `static/` | Template HTML, CSS, dan JavaScript lokal untuk formulir periode |
| `personel/ketersediaan.py`, `personel/management/commands/seed_demo.py` | Pemeriksaan ketersediaan satu shift dan pembuatan data fiktif |
| `scripts/siapkan_env.py`, `.env.example` | Pembuatan dan contoh konfigurasi privat |
| `requirements.txt`, `tests/` | Versi dependensi instalasi Windows dan pengujian halaman, operator, periode, serta data demo |
| `AGENTS.md` | Instruksi pemeriksaan, commit, dan push setiap tahap |

## Penyimpanan lokal

Simpan unggahan di `media/`, ekspor PDF di `exports/`, dan cadangan database di `backups/`. Git mengabaikan direktori tersebut, `.env` beserta varian lokalnya, `.venv/`, serta database SQLite dan file pendampingnya. Simpan kredensial dan data personel asli hanya di komputer admin. Simpan kode sumber, migration, dokumentasi, dan perintah pembuat data demo fiktif di Git.
