# Sistem Penjadwalan Piket Kantor

## Mulai cepat di Windows

1. Siapkan **Python 3 untuk Windows**. Jika perlu memasang Python, CPython 3.12, 3.13, dan 3.14 edisi x64 standar sudah pernah lulus pengujian proyek. Aktifkan Python Launcher atau **Add python.exe to PATH** agar peluncur dapat menemukan instalasinya. [Unduhan Python untuk Windows](https://www.python.org/downloads/windows/)
2. Ekstrak **seluruh isi** `aplikasi-piket.zip` ke folder baru yang bisa Anda tulisi. Buka folder **aplikasi-piket** di dalam hasil ekstraksi.
3. Klik dua kali **jalankan.bat**. Siapkan koneksi internet untuk pemasangan dependensi pertama kali. Biarkan jendela peluncur terbuka selama bekerja.
4. Saat diminta, buat akun admin dengan nama pengguna dan kata sandi pribadi. Setelah alamat aplikasi muncul, buka [Piket Kantor](http://127.0.0.1:8000/) dan klik **Masuk** setelah mengisi kredensial.
5. Buka **Data Personel → Personel** untuk melihat 36 personel fiktif beserta NIP/NRP, pangkat, dan statusnya. Untuk draf pertama, buka **Jadwal Bulanan**, pilih bulan (misalnya Januari 2027), klik **Buka bulan**, pilih **Mulai tanpa histori**, lalu klik **Buat Draf**.

Jadwal awal sengaja kosong agar Anda bisa menyusun draf sendiri. Semua langkah di atas menggunakan database dalam paket di port 8000. Untuk berhenti, tekan `Ctrl+C` di jendela peluncur. Pada hari berikutnya, klik **jalankan.bat** dari folder ekstraksi yang sama agar akun, perubahan personel, dan jadwal Anda tersedia kembali.

## Panduan lanjutan

Aplikasi Django untuk satu komputer admin Windows. Setelah masuk, admin bekerja dari dashboard untuk melihat shift yang sedang berlangsung, menyusun dan memeriksa draf bulanan, lalu mencatat pengesahan pejabat. Menu **Aturan Piket** memuat [sepuluh aturan kantor](docs/aturan-piket.md).

### Kompatibilitas Python

**Minimum menurut metadata paket adalah Python 3.12.** Dari 17 dependensi terkunci, NumPy 2.5.5 menetapkan batas bawah tertinggi (`Requires-Python >=3.12`). Wheel Windows x64 yang cocok untuk seluruh dependensi tersedia bersama pada CPython standar 3.12, 3.13, dan 3.14. OR-Tools 9.15.6755 menyediakan wheel khusus tiap versi tersebut dan belum menyediakan wheel untuk 3.15 atau varian *free-threaded*. [Metadata NumPy](https://pypi.org/project/numpy/2.5.5/) · [Berkas rilis OR-Tools](https://pypi.org/project/ortools/9.15.6755/#files)

**Hasil pengujian Windows x64.** Pada 3.12.13, 3.13.13, 3.14.4, dan 3.14.7, dependensi terkunci berhasil dipasang dan pengujian aplikasi lulus. Pada 3.11.15, pip tidak menemukan distribusi NumPy 2.5.5 yang cocok. Pada 3.15.0, pip tidak menemukan distribusi OR-Tools 9.15.6755 yang cocok dan peluncur berhasil melanjutkan ke 3.14.7. Hasil Linux 3.13 dari pengujian sebelumnya dicatat terpisah.

**Cara peluncur memilih Python.** Peluncur memeriksa `.venv` yang sudah ada terlebih dahulu. Jika perlu membuat lingkungan baru, peluncur mencoba interpreter Python 3 dari Python Launcher (`py`) dan PATH, mulai dari nomor versi tertinggi. Dalam setiap `.venv` kandidat, peluncur memasang `requirements.txt`, menjalankan `pip check`, mengimpor Django, OR-Tools CP-SAT, NumPy, pandas, ReportLab, Pillow, Markdown, dan python-dotenv, lalu menjalankan `manage.py check`. Kandidat pertama yang lulus semuanya digunakan. Pada pembukaan berikutnya pip dapat memakai paket yang sudah terpasang.

Jika percobaan gagal, jendela menampilkan tahap dan penyebabnya sebelum mencoba interpreter berikutnya. Bila lingkungan pengganti berhasil, folder lama disimpan sebagai `.venv-sebelumnya-…` di folder proyek. Bila semua kandidat gagal, peluncur mengembalikan folder lama ke nama `.venv`. Pembuatan akun dan migration baru berjalan setelah lingkungan lulus pemeriksaan.

### Membangun ZIP distribusi dari clone GitHub

Dari clone repositori dengan Git dan dependensi proyek terpasang, jalankan di PowerShell:

```powershell
.\.venv\Scripts\python.exe scripts\buat_paket.py
```

Bagikan **dist/aplikasi-piket.zip**. Skrip menyalin berkas aplikasi ke folder sementara, menjalankan migration dan `seed_demo` di sana, lalu mengemas database baru. Setiap ZIP dimulai dengan 36 identitas contoh, enam pangkat, lima periode ketidakhadiran, serta nol akun dan jadwal. Simpan cadangan instalasi kerja secara terpisah.

### Instalasi manual dari clone GitHub

Clone GitHub berisi source. Langkah manual berikut membuat database kerja kosong. Pengguna ZIP dapat langsung mengikuti **Mulai cepat di Windows**. Jalankan PowerShell dari folder proyek. Setelah dependensi terpasang, aplikasi dapat digunakan secara luring.

1. Gunakan pemilih interpreter yang sama dengan peluncur untuk membuat atau memeriksa `.venv` dan memasang dependensi.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\pilih_python.ps1
   .\.venv\Scripts\python.exe --version
   ```

2. Setelah pemilih melaporkan seluruh pemeriksaan lulus, buat kunci rahasia khusus komputer ini.

   ```powershell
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

4. Buat akun admin lokal sekali. Isikan nama pengguna dan kata sandi pilihan Anda di terminal.

   ```powershell
   .\.venv\Scripts\python.exe manage.py createsuperuser
   ```

## Menjalankan aplikasi

Klik dua kali **jalankan.bat** di folder proyek. Jendela peluncur menampilkan alamat aplikasi atau langkah instalasi yang masih diperlukan. Biarkan jendelanya terbuka selama bekerja. Untuk menjalankan dari PowerShell, gunakan perintah berikut.

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Buka [Piket Kantor di localhost](http://127.0.0.1:8000/). Halaman awal menampilkan formulir masuk. Jika sesi admin masih aktif, dashboard langsung terbuka. Server memakai waktu Asia/Jakarta dan melayani aset lokal di alamat loopback. Tekan `Ctrl+C` pada terminal server untuk menghentikannya.

## Akun admin dan halaman operator

**Masuk di komputer admin**

1. Buka [halaman login aplikasi](http://127.0.0.1:8000/).
2. Isi nama pengguna akun staf atau admin dan kata sandi lokalnya.
3. Klik **Masuk** untuk membuka dashboard. Jika Anda membuka tautan internal terlebih dahulu, misalnya **Jadwal Bulanan**, aplikasi akan mengembalikan Anda ke halaman tersebut sesuai izin akun.

Akun tersimpan di database SQLite pada komputer admin.

Untuk memperbarui instalasi Tahap 1, hentikan server sebelumnya, jalankan migration, lalu nyalakan kembali server. Jalankan `createsuperuser` sekali jika belum memiliki akun admin. Isi nama pengguna dan kata sandi sendiri pada prompt PowerShell.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Pilih menu dari dashboard. Klik **Piket Kantor** untuk kembali ke dashboard atau **Keluar** untuk mengakhiri sesi dan kembali ke formulir masuk. Akun staf aktif dapat mengelola ketiga daftar. Gunakan akun superuser lokal untuk mengakses seluruh pengaturan.

| Halaman | Cara menggunakan |
| --- | --- |
| [Dashboard](http://127.0.0.1:8000/dashboard/) | Lihat PA Jaga dan Anggota pada shift resmi yang sedang berlangsung serta shift berikutnya. Tautan draf ditampilkan terpisah. |
| [Aturan Piket](http://127.0.0.1:8000/aturan-piket/) | Pilih satu dari sepuluh poin pada daftar isi untuk menuju aturan terkait. |
| [Jadwal Bulanan](http://127.0.0.1:8000/jadwal/) | Pilih bulan, buat atau bandingkan versi, periksa tugas berlaku beserta rekap, dan catat pengesahan. |
| [Personel](http://127.0.0.1:8000/personel/) | Tambah personel, cari nama atau NIP/NRP, dan saring status. Pilih nama untuk mengubah data, mencatat tanggal pindah, atau memeriksa shift pada tanggal tertentu. |
| [Pangkat](http://127.0.0.1:8000/pangkat/) | Tambah pangkat sebelum menambahkan personel pertama. Pilih pangkat untuk mengubah kelompok, nama, atau tingkat. Angka lebih besar berarti tingkat lebih tinggi. |
| [Ketidakhadiran](http://127.0.0.1:8000/ketidakhadiran/) | Catat cuti, dinas luar, pendidikan, atau BP. Pilih periode untuk mengubah catatan. |
| [Pengaturan](http://127.0.0.1:8000/admin/) | Kelola hari libur, judul dokumen, jabatan pengesah, dan jam serah terima. Nilai awal serah terima adalah 08.00 WIB. |

**Status personel** pada daftar berlaku pada waktu WIB yang ditampilkan. Pemeriksaan di halaman edit personel mencakup seluruh shift dari jam serah terima sampai jam yang sama keesokan harinya. Pindah tugas berlaku sejak pukul 00.00 WIB pada tanggal efektif. Personel tetap tersimpan beserta riwayat ketidakhadirannya.

**Periode sehari penuh** mencakup tanggal pertama dan tanggal terakhir. Misalnya, cuti tanggal 7–9 Desember berakhir tanggal 10 Desember pukul 00.00 WIB. Untuk mencatat **kepulangan dari BP**, buka catatan BP terbuka dan isi waktu selesai. Jika BP awalnya sehari penuh dan personel kembali pada jam tertentu, kosongkan centang **Sehari penuh**, periksa waktu mulai, lalu isi waktu kembali. Setelah menyimpan, buka nama personel dan pilih **Periksa shift**. Kepulangan tepat saat serah terima membolehkan penugasan sejak saat itu jika personel memenuhi syarat lainnya.

## Meninjau dan mencatat pengesahan

**Urutan kerja harian**

1. Di **Ketidakhadiran**, catat rentang cuti, dinas luar, pendidikan, atau BP.
2. Di **Jadwal Bulanan**, pilih bulan, buat draf, lalu pilih **Periksa Draf**.
3. Sebelum **Catat Pengesahan**, buka **Pengaturan → Pengaturan dokumen**. Isi kop sesuai naskah kantor, nama, pangkat dan identitas pejabat, serta keterangan lampiran bila ada. Pada formulir pengesahan, isikan nomor dan tanggal dokumen jika tersedia. Aplikasi menyimpan PDF resmi bersamaan dengan keputusan pejabat.
4. Bila personel berhalangan, buka **Ganti Petugas** dari shift atau catatan ketidakhadiran. Tinjau kedua peran, simpan revisi, periksa, lalu catat pengesahannya.
5. Buka versi yang diinginkan dari **Jadwal Bulanan**. Periksa bulan, nomor versi dan status di bagian **Pemeriksaan dan pengesahan**. Pilih **Unduh PDF Draf** atau **Unduh PDF Resmi**. Cetakan resmi lama dapat dibuka kembali melalui versi berstatus **Arsip resmi**.

**Pemeriksaan draf**

1. Di **Jadwal Bulanan**, pilih bulan tujuan lalu klik **Buka bulan**. Aplikasi otomatis membaca versi resmi aktif dari bulan kalender sebelumnya di database lokal. Misalnya, untuk Januari 2027, tulisan **Histori: Desember 2026 · versi resmi 2** berarti draf akan menggunakan jadwal dasar Desember versi 2. Tugas Sabtu dan kewajiban Kamis tetap mengikuti petugas dasar meskipun ada pengganti.
   - Jika bulan sebelumnya baru memiliki draf, catat pengesahannya dahulu. Revisi menjadi sumber histori setelah disahkan.
   - Jika belum ada jadwal bulan sebelumnya, pilih **Mulai tanpa histori** untuk bulan pertama. Untuk membawa histori dari instalasi lain, pilih **Impor JSON dari instalasi lain (lanjutan)** lalu unggah ringkasannya.
   - **Personel yang dikecualikan** langsung menampilkan semua periode aktif yang beririsan dengan shift bulan tujuan, termasuk shift terakhir yang selesai pada bulan berikutnya. Gunakan **Pilih catatan ketidakhadiran** untuk mencari nama, jenis, atau periode dan menuju entri tersebut.
   - Jika catatan belum ada, klik **Tambah ketidakhadiran**, isi periode lalu klik **Simpan dan pilih**. Untuk BP terbuka, kosongkan waktu selesai. Catatan langsung tersimpan di **Ketidakhadiran**.
   - Klik **×**, periksa nama dan periode, lalu pilih **Batalkan pengecualian** untuk membatalkan seluruh catatan di **Ketidakhadiran**, termasuk tanggal di bulan lain. **Kembali** atau Escape menutup dialog. Gunakan **Edit periode** jika hanya sebagian tanggal yang perlu diubah. Riwayat pembatalan tetap tersimpan. Catatan lain yang bertumpang tindih tetap menghalangi penugasan.
   - Jika periode berubah di tab lain, aplikasi menampilkan daftar terbaru untuk ditinjau sebelum draf dapat dibuat. Pada detail versi baru, **Rekap personel → Pengecualian saat penyusunan** menunjukkan periode yang dipakai untuk versi tersebut. Perubahan jadwal resmi tetap melalui revisi dan pengesahan.
2. Klik **Buat Draf** atau **Buat versi draf baru**. Jika versi resmi berubah saat formulir terbuka, aplikasi menampilkan sumber terbaru. Tinjau nomor versinya lalu klik lagi untuk menyusun. Draf dengan solusi sah dapat ditinjau meskipun pemerataan belum terbukti optimal. Waktu habis sebelum ada solusi dan kondisi yang terbukti mustahil menghasilkan pesan tersendiri.
3. Buka versi yang akan disahkan. Tabel utama menampilkan jadwal berlaku dalam WIB. Buka **Pengganti** untuk membandingkan kedua pasangan dan alasannya. Rekap memisahkan tugas dasar, tugas berlaku, Sabtu dasar, dan Sabtu aktual. Cadangan yang bertugas sebagai pengganti tetap tercatat dalam rekap aktual.
4. Klik **Periksa Draf**. Halaman menyimpan waktu pemeriksaan dan menampilkan temuannya. Jika lulus, isi tanggal keputusan pejabat dan referensi surat bila ada, lalu klik **Catat Pengesahan**. Aplikasi memeriksa kembali ketersediaan sepanjang shift, jam serah terima, dan sumber histori sebelum mencatat pengesahan oleh Kapussiber Inteltekhan BIK Intelhan Kemhan.
5. Jika cuti baru berbenturan, lihat nama dan tanggal terdampak. Buat draf baru dan periksa lagi. Jika versi resmi bulan lalu berubah, susun versi baru dengan histori resmi itu. Versi resmi lama beserta catatan pengesahan tetap dapat dibuka sebagai arsip.

Dashboard berganti shift tepat pada jam serah terima menurut Asia/Jakarta. Pada pukul 07.59 dengan pengaturan 08.00, dashboard menunjuk tanggal kemarin. Tepat pukul 08.00 dashboard menunjuk tanggal hari ini. Hanya jadwal resmi aktif yang memasok nama petugas. Perubahan ketersediaan setelah pengesahan memunculkan peringatan.

Superuser dapat menjalankan seluruh alur. Untuk akun staf terbatas, berikan izin Django `penjadwalan.add_versijadwal` untuk membuat draf, `penjadwalan.change_versijadwal` untuk merekam pemeriksaan, dan `penjadwalan.add_pengesahan` untuk mencatat pengesahan. Staf tanpa izin tersebut dapat membaca dashboard dan versi.

Pencatatan ketidakhadiran memerlukan izin `personel.add_ketidakhadiran`. Mengedit atau membatalkan periode memerlukan `personel.change_ketidakhadiran`, baik dari Buat Draf maupun menu Ketidakhadiran.

## Membuka mode simulasi di browser

Biarkan server kerja berjalan pada port 8000. Buka terminal PowerShell kedua di folder proyek. Perintah berikut memakai `simulasi.sqlite3`. Jalankan `createsuperuser` sekali jika database simulasi belum memiliki akun admin. Tentukan kata sandi simulasi pada prompt.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py createsuperuser --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001 --settings=config.simulasi
```

Buka [halaman masuk simulasi](http://127.0.0.1:8001/) atau [jadwal simulasi Januari 2027](http://127.0.0.1:8001/jadwal/?bulan=2027-01). Penanda **Mode simulasi** terlihat sejak halaman login. Akun, sesi browser, dan data simulasi terpisah dari mode kerja. Jika sudah memiliki draf Januari–Februari di database simulasi, buka versi yang tersimpan. Pada instalasi baru, ikuti **Simulasi pertama** di bawah untuk mengisi data simulasi dan menyusun kedua draf.

## Data demo Desember 2026

Jalankan dari PowerShell di folder proyek setelah migration.

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo --settings=config.simulasi
```

Demo berisi 36 personel laki-laki fiktif dengan nama lengkap tetap untuk setiap NIP/NRP **000SIM001–000SIM036**. Nomor 01–32 menjadi kelompok simulasi utama, 33–34 contoh BP, dan 35–36 contoh pindah tugas. Enam pangkat memiliki tingkat berbeda. **Urutan tingkat lintas TNI/PNS pada data demo hanya untuk simulasi.**

| Personel | Contoh periode (WIB) |
| --- | --- |
| 000SIM001 · Arga Pradana | Cuti sehari penuh 7–9 Desember, kembali 10 Desember pukul 00.00. |
| 000SIM002 · Aditya Nugraha | Dinas luar 12 Desember pukul 13.00 sampai 13 Desember pukul 08.00. Coba periksa shift 12 dan 13 Desember untuk melihat perbedaannya. |
| 000SIM003 · Dimas Wicaksana | Pendidikan sehari penuh 14–18 Desember, kembali 19 Desember pukul 00.00. |
| 33 dan 34 | BP 33 terbuka sejak 30 November pukul 08.00. BP 34 mulai 25 November pukul 08.00 dan selesai 1 Januari 2027 pukul 08.00. |
| 35 dan 36 | Pindah tugas efektif masing-masing 15 November dan 1 Desember 2026. |

`seed_demo` menambahkan baris demo yang belum ada. Untuk personel lama, perintah mengganti nama hanya jika NIP/NRP dan nama masih persis cocok dengan data bawaan rilis terdahulu. Misalnya, `000SIM002` dengan nama “Petugas Simulasi 02” atau “Nadia Larasati” diperbarui menjadi “Aditya Nugraha”. Jumlah nama yang diperbarui ditampilkan setelah perintah selesai. Kode demo tetap menjaga perubahan operator pada nama, NIP/NRP, pangkat, dan waktu kembali. Benturan identitas dengan data lokal lain membatalkan transaksi.

Setelah pembaruan, muat ulang halaman **Personel**. Versi jadwal baru memakai nama terkini. Versi jadwal yang sudah tersimpan dan PDF resmi yang sudah diarsipkan tetap menampilkan nama saat versi tersebut dibuat.

## Menyusun dan memeriksa draf bulanan

Semua contoh di bagian ini memakai **simulasi.sqlite3** di folder proyek. Opsi `--settings=config.simulasi` memilih database tersebut untuk satu perintah. Untuk instalasi kerja, terapkan migration dengan `.\.venv\Scripts\python.exe manage.py migrate`. Gunakan konfigurasi biasa ketika memang ingin menyusun jadwal dari data operator.

### Simulasi pertama

Dari folder proyek, siapkan database demo dan buat dua draf berurutan. Contoh ini dimulai pada Januari 2027 agar Sabtu 30 Januari dan Kamis 4 Februari berada di dua bulan berbeda.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py seed_demo --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py buat_jadwal 2027-01 --tanpa-histori --dua-bulan --batas-detik 30 --settings=config.simulasi
```

Dengan `--tanpa-histori`, rotasi pasangan, larangan mengulang nomor tanggal, larangan Sabtu dua bulan beruntun, serta jeda dan Kamis bawaan dari bulan sebelumnya belum dapat diperiksa untuk bulan pertama. Dalam simulasi, `--dua-bulan` memilih draf yang baru dibuat sebagai histori bulan kedua saat belum ada versi resmi. Versi resmi aktif mendapat prioritas di kedua mode. Pemeriksaan dan penyimpanan dua bulan dalam perintah ini berada dalam satu transaksi.

Jika kedua draf sudah tersedia, langsung periksa versi yang diinginkan. Opsi `--rincian` menampilkan nama, NIP/NRP, pangkat, tingkat, dan peran dasar serta berlaku untuk setiap tanggal.

```powershell
.\.venv\Scripts\python.exe manage.py periksa_jadwal 2027-01 --versi 1 --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py periksa_jadwal 2027-02 --versi 1 --rincian --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py periksa_jadwal 2027-02 --versi 1 --operasional --settings=config.simulasi
```

Untuk membuat **satu bulan** dalam simulasi saat Februari hanya memiliki draf, pilih versi historinya secara eksplisit. Bila Februari telah disahkan, hilangkan `--histori-draf 1` agar perintah mengambil versi resmi. Batas waktu pencarian standar 20 detik per bulan dan dapat diubah dengan `--batas-detik`.

```powershell
.\.venv\Scripts\python.exe manage.py buat_jadwal 2027-03 --histori-draf 1 --batas-detik 30 --settings=config.simulasi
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

Ringkasan mencantumkan pasangan, beban dan Sabtu dasar serta berlaku per orang, cadangan, perbedaan tugas, dan kewajiban lintas bulan. Cadangan adalah kandidat yang tersedia setidaknya untuk satu shift dan tidak memiliki pasangan bulanan. Ia masih dapat bertugas sebagai pengganti. Penugasan dasar tetap menentukan rotasi, kewajiban Kamis, dan kuota Sabtu. Versi baru berstatus **draf** sampai pengesahan dicatat.

**Contoh dari simulasi yang diperiksa.** Pada Sabtu 30 Januari 2027, personel `000SIM018` dan `000SIM021` mendapat tugas dasar. Keduanya bebas dari tugas dasar pada 31 Januari–3 Februari. Cuti `000SIM018` pada 5 Februari pukul 06.00–10.00 WIB beririsan selama dua jam dengan akhir shift Kamis 4 Februari. Draf Februari v1 mencatat `000SIM018` dan `000SIM021` pada jadwal dasar. Pada jadwal berlaku, `000SIM022` menggantikan `000SIM018`. Identitas tersebut dapat dicari di halaman Personel meskipun nama pada draf lama berbeda dari nama terkini.

Untuk mengulangi pengujian dengan data sementara, jalankan perintah berikut. Tes memilih kasus dari hasil solver, mencatat cuti, memeriksa jadwal berlaku dan rotasi, lalu menguji bahwa laporan versi lama tetap sama setelah data pangkat diubah.

```powershell
.\.venv\Scripts\python.exe manage.py test tests.test_jadwal
```

## Struktur proyek

Panduan [Ganti Petugas dan PDF per versi](docs/penggantian.md) menjelaskan cara meninjau satu shift atau seluruh rentang ketidakhadiran, mengesahkan revisi, dan membuka cetakan lama.

| Lokasi | Kegunaan |
| --- | --- |
| `config/`, `manage.py` | Konfigurasi Django, alamat halaman, dan perintah pengelolaan |
| `personel/`, `penjadwalan/`, `laporan/` | Aplikasi per fungsi beserta direktori migration masing-masing |
| `docs/aturan-piket.md` | Sumber isi halaman internal Aturan Piket |
| `templates/`, `static/` | Template HTML, CSS, dan JavaScript lokal untuk formulir periode |
| `personel/ketersediaan.py`, `personel/management/commands/seed_demo.py` | Pemeriksaan ketersediaan satu shift dan pembuatan data fiktif |
| `scripts/siapkan_env.py`, `.env.example` | Pembuatan dan contoh konfigurasi privat |
| `requirements.txt`, `tests/` | Versi dependensi instalasi Windows dan pengujian halaman, operator, periode, serta data demo |
| `AGENTS.md` | Instruksi pemeriksaan, commit, dan push setiap tahap |

## Penyimpanan lokal

Simpan unggahan di `media/`, ekspor PDF di `exports/`, dan cadangan database di `backups/`. Git mengabaikan direktori tersebut, `.env` beserta varian lokalnya, `.venv/`, serta database SQLite dan file pendampingnya. Simpan kredensial dan data personel asli hanya di komputer admin. Simpan kode sumber, migration, dokumentasi, dan perintah pembuat data demo fiktif di Git.

### Cadangkan dan pulihkan database kerja

Arsip PDF resmi, akun lokal, personel, dan riwayat pengesahan berada di `db.sqlite3`. Folder `exports/` berisi salinan yang diunduh. Skrip berikut memakai fasilitas pencadangan SQLite, memeriksa integritas salinan, dan hanya menulis ke nama berkas baru.

```powershell
$capWaktu = Get-Date -Format yyyyMMdd-HHmmss
$cadangan = ".\backups\piket-$capWaktu.sqlite3"
.\.venv\Scripts\python.exe .\scripts\salin_database.py .\db.sqlite3 $cadangan
```

Simpan salinan cadangan di lokasi privat yang terpisah dari komputer kerja. Simpan juga `.env` secara privat dan `media/` bila berisi unggahan kantor.

Untuk pemulihan, siapkan **folder proyek baru** dengan versi aplikasi yang sama, Python, `.venv`, dependensi, dan `.env`. Lakukan pemulihan sebelum menjalankan migration atau server di folder itu, saat `db.sqlite3` tujuan belum ada. Salin satu berkas cadangan pilihan ke `.\backups\untuk-dipulihkan.sqlite3`, lalu jalankan dari folder baru tersebut.

```powershell
.\.venv\Scripts\python.exe .\scripts\salin_database.py .\backups\untuk-dipulihkan.sqlite3 .\db.sqlite3
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8002
```

Masuk dengan akun dari cadangan. Buka [Jadwal Bulanan hasil pemulihan](http://127.0.0.1:8002/jadwal/) dan unduh PDF resmi dari versi terdahulu. Cocokkan dengan salinan sebelumnya menggunakan `Get-FileHash -Algorithm SHA256`. Setelah hasilnya sesuai, hentikan kedua server dengan Ctrl+C dan gunakan **jalankan.bat** dari folder hasil pemulihan untuk kembali ke port 8000.
