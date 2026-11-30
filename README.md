# Sistem Penjadwalan Piket Kantor

Aplikasi Django untuk satu komputer admin Windows. Beranda menyajikan [aturan piket](docs/aturan-piket.md). Admin mengelola personel, pangkat/golongan, dan ketidakhadiran melalui website. Pada Tahap 3, admin menyusun dan memeriksa draf bulanan dari PowerShell.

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

## Menyusun dan memeriksa draf bulanan

Semua contoh di bagian ini memakai **simulasi.sqlite3** di folder proyek. Opsi `--settings=config.simulasi` memilih database tersebut untuk satu perintah. Untuk instalasi kerja, terapkan migration dengan `.\.venv\Scripts\python.exe manage.py migrate`. Gunakan konfigurasi biasa ketika memang ingin menyusun jadwal dari data operator.

### Simulasi pertama

Dari folder proyek, siapkan database demo dan buat dua draf berurutan. Contoh ini dimulai pada Januari 2027 agar Sabtu 30 Januari dan Kamis 4 Februari berada di dua bulan berbeda.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py seed_demo --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py buat_jadwal 2027-01 --tanpa-histori --dua-bulan --batas-detik 30 --settings=config.simulasi
```

Dengan `--tanpa-histori`, rotasi pasangan, larangan mengulang nomor tanggal, larangan Sabtu dua bulan beruntun, serta jeda dan Kamis bawaan dari bulan sebelumnya belum dapat diperiksa untuk bulan pertama. Untuk bulan kedua, mesin otomatis memakai versi tersimpan bulan pertama. Pemeriksaan dan penyimpanan dua bulan dalam perintah ini berada dalam satu transaksi.

Jika kedua draf sudah tersedia, langsung periksa versi yang diinginkan. Opsi `--rincian` menampilkan nama, NIP/NRP, pangkat, tingkat, dan peran dasar serta berlaku untuk setiap tanggal.

```powershell
.\.venv\Scripts\python.exe manage.py periksa_jadwal 2027-01 --versi 1 --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py periksa_jadwal 2027-02 --versi 1 --rincian --settings=config.simulasi
```

Untuk membuat **satu bulan** setelah Februari, jalankan perintah berikut. Batas waktu pencarian standar 20 detik per bulan dan dapat diubah dengan `--batas-detik`.

```powershell
.\.venv\Scripts\python.exe manage.py buat_jadwal 2027-03 --batas-detik 30 --settings=config.simulasi
```

Menjalankan penyusunan lagi untuk bulan yang sama akan ditolak. Tambahkan `--versi-baru` jika memang ingin membuat draf berikutnya. Setiap draf menyimpan versi bulan sebelumnya yang dipakai. Draf bulan berikutnya yang telah tersimpan tetap merujuk ke versi lamanya. Untuk mengikuti perubahan, buat juga versi baru bulan berikutnya. Pemeriksaan tanpa `--versi` menampilkan versi terbaru.

### Memulai dengan ringkasan histori

Jika riwayat bulan sebelumnya berasal dari instalasi lain, ekspor ringkasannya dari instalasi sumber. Simpan berkas ini dalam folder cadangan lokal karena berisi NIP/NRP dan tanggal tugas.

```powershell
New-Item -ItemType Directory -Force .\backups | Out-Null
.\.venv\Scripts\python.exe manage.py periksa_jadwal 2027-01 --versi 1 --ekspor-histori .\backups\histori-2027-01.json --settings=config.simulasi
```

Pada instalasi tujuan yang memiliki personel dengan NIP/NRP yang cocok dan belum memiliki draf Januari, salin berkas ke folder `backups`, lalu jalankan:

```powershell
.\.venv\Scripts\python.exe manage.py buat_jadwal 2027-02 --histori .\backups\histori-2027-01.json --settings=config.simulasi
```

Ringkasan JSON juga dapat disiapkan dari catatan kantor. Gunakan empat isian berikut. Identitas harus berupa teks agar nol di depan tetap tersimpan.

| Isian | Isi |
| --- | --- |
| `periode` | Bulan sebelumnya dalam format `YYYY-MM`. |
| `pasangan` | Daftar pasangan tetap, masing-masing berupa daftar dua NIP/NRP. Keluarkan pasangan Kamis bawaan dari daftar bulanan. |
| `dasar` | Objek dengan satu entri per tanggal kalender. Kunci berbentuk `YYYY-MM-DD`, nilainya dua NIP/NRP dasar hari itu. Seluruh tanggal diperlukan untuk menelusuri nomor tanggal, tugas Sabtu, dan masa bebas Minggu–Rabu. |
| `kamis_lintas` | Objek yang memetakan tanggal Kamis bulan berikutnya ke dua NIP/NRP dasar Sabtu asal. Gunakan `{}` bila tidak ada kewajiban terbuka. |

### Membaca hasil

Mesin menggunakan `tersedia_untuk_shift` yang juga dipakai halaman Personel. Setiap versi merekam jam serah terima, ketersediaan sepanjang shift, identitas dan pangkat saat penyusunan, pasangan bulanan, peran dasar serta berlaku, alasan penggantian, dan kewajiban tiap Sabtu. Pemeriksa independen mengaudit aturan sebelum penyimpanan dan memeriksa ulang baris yang tersimpan. Perubahan data master kelak tidak mengubah laporan versi lama.

CP-SAT terlebih dahulu mencoba satu susunan pasangan untuk memperoleh draf awal. Bila diperlukan, pencarian dilanjutkan dengan seluruh pilihan pasangan. Sasaran pemerataan mengutamakan jumlah tugas berlaku dalam kisaran rata-rata kandidat, lalu mengurangi penumpukan tugas dalam rentang empat hari. Ini sasaran lunak. Hasil sah dapat disimpan ketika pemerataan belum terbukti optimal. Bila terbukti mustahil atau waktu habis sebelum solusi ditemukan, perintah melaporkan hasil tersebut dan membatalkan penyimpanan.

Ringkasan mencantumkan pasangan, beban dan Sabtu dasar serta berlaku per orang, cadangan, perbedaan tugas, dan kewajiban lintas bulan. Cadangan adalah kandidat yang tersedia setidaknya untuk satu shift dan tidak memiliki pasangan bulanan. Ia masih dapat bertugas sebagai pengganti. Penugasan dasar tetap menentukan rotasi, kewajiban Kamis, dan kuota Sabtu. Semua versi pada tahap ini berstatus **draf**.

**Contoh dari simulasi yang diperiksa.** Pada Sabtu 30 Januari 2027, Petugas Simulasi 18 dan 21 mendapat tugas dasar. Keduanya bebas dari tugas dasar pada 31 Januari–3 Februari. Untuk menguji penggantian, pada database simulasi ditambahkan cuti Petugas 18 tanggal 5 Februari pukul 06.00–10.00 WIB. Dua jam pertama cuti beririsan dengan akhir shift Kamis 4 Februari. Draf Februari v1 tetap mencatat 18 dan 21 pada jadwal dasar, sedangkan jadwal berlaku mencatat 22 dan 21. Nomor petugas dapat berbeda pada penyusunan baru.

Untuk mengulangi pengujian dengan data sementara, jalankan perintah berikut. Tes memilih kasus dari hasil solver, mencatat cuti, memeriksa jadwal berlaku dan rotasi, lalu menguji bahwa laporan versi lama tetap sama setelah data pangkat diubah.

```powershell
.\.venv\Scripts\python.exe manage.py test tests.test_jadwal
```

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
