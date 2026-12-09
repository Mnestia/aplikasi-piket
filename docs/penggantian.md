# Ganti Petugas

Dari folder proyek, jalankan perintah berikut di PowerShell untuk memperbarui instalasi kerja dan membuka server.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Untuk mencoba dengan data fiktif, gunakan database simulasi dan akun staf simulasi yang dijelaskan di README.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --settings=config.simulasi
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001 --settings=config.simulasi
```

## Pilih penugasan

- **Satu shift.** Buka [Jadwal Bulanan](http://127.0.0.1:8000/jadwal/), pilih versi, lalu buka **Ganti Petugas** pada baris shift. Pilih nama petugas berlaku yang akan diganti.
- **Rentang ketidakhadiran.** Buka [Ketidakhadiran](http://127.0.0.1:8000/ketidakhadiran/), catat periodenya, lalu pilih **Ganti Petugas** pada catatan tersebut. Daftar memuat shift yang bertabrakan dengan periode itu, termasuk shift bulan sebelumnya yang masih berlangsung. Misalnya, dinas mulai Minggu pukul 06.00 dapat memengaruhi shift Sabtu yang selesai pukul 08.00. Jika dinas mulai tepat pukul 08.00, shift Sabtu sudah selesai.
- Dalam simulasi, gunakan [Jadwal Bulanan simulasi](http://127.0.0.1:8001/jadwal/) atau [Ketidakhadiran simulasi](http://127.0.0.1:8001/ketidakhadiran/).

Untuk setiap bulan, aplikasi melanjutkan draf revisi terakhir yang berasal dari versi resmi aktif. Jika belum ada revisi, versi resmi menjadi sumber. Sebelum pengesahan pertama, aplikasi memakai draf terbaru. Peringatan pada daftar ketidakhadiran tetap merujuk ke petugas versi resmi sampai admin mencatat pengesahan.

## Tinjau dan sahkan

1. Pilih pengganti untuk setiap shift. Daftar kandidat menampilkan beban aktual pada versi sumber bulan itu, diurutkan dari beban terendah. Jika kedua petugas berhalangan, isi kedua kursi. Formulir menampilkan pemberitahuan bila pengganti langsung tidak tersedia.
2. Isi alasan lalu pilih **Periksa dan tinjau perubahan**. Bandingkan PA Jaga dan Anggota sebelum dan sesudah pada setiap tanggal. Peran pasangan baru mengikuti tingkat pangkat pada saat revisi. Pada Kamis wajib, petugas dasar yang tersedia tetap bertugas.
3. Pilih **Simpan draf revisi**. Aplikasi memeriksa kembali ketersediaan dan aturan bulan terkait, lalu menyimpan seluruh perubahan sekaligus. Jika ada konflik lain pada bulan tersebut, lihat tanggal pada pesan pemeriksaan. Untuk menyusun ulang seluruh jadwal, gunakan **Buat versi draf baru** di Jadwal Bulanan.
4. Buka setiap draf hasil revisi. **Riwayat penggantian** berisi versi asal, pasangan sebelum dan sesudah, alasan, admin pencatat, waktu, dan status pengesahan. Untuk rentang lintas bulan, periksa dan sahkan mulai dari bulan paling awal. Pilih **Periksa Draf**, kemudian **Catat Pengesahan** setelah keputusan pejabat diterima.

Admin staf memerlukan izin Django `penjadwalan.add_revisipetugas` untuk membuat revisi. Pemeriksaan dan pengesahan memakai izin yang sama dengan draf bulanan. Pengganti Sabtu mendapat tambahan pada rekap Sabtu aktual. Kewajiban Kamis, kuota Sabtu dasar, serta larangan Sabtu bulan berikutnya mengikuti petugas dasar.

## Cetakan dan versi terdahulu

Di detail versi, gunakan **Unduh PDF Draf** atau **Unduh PDF Resmi**. Nama berkas memuat bulan, nomor versi, dan edisi. PDF resmi baru disimpan di database pada saat pengesahan, termasuk kop, identitas pejabat, dan petugas berlaku pada versi itu. PDF draf disimpan pada unduhan pertama. Dari daftar versi, buka kembali versi yang sama untuk memperoleh salinan identik setelah revisi disahkan. Cadangan database mencakup arsip ini.

Lima kolom pada PDF resmi baru memuat nomor, nama, pangkat/golongan dan NRP/NIP, jabatan piket, serta tanggal piket. Dalam setiap shift, PA Jaga tercetak di atas Anggota. Alasan penggantian dapat dilihat di kolom Keterangan pada PDF draf dan di riwayat penggantian pada halaman detail versi.

PDF resmi yang pernah diunduh pada Tahap 5 tetap tersedia dalam format asal. Untuk pengesahan lama yang belum memiliki PDF tersimpan, aplikasi mencetak data yang tercatat pada versi dan pengesahan itu. Kolom kop serta identitas pejabat yang belum direkam saat itu dibiarkan kosong. Draf Tahap 5 yang sudah diarsipkan memiliki tautan tersendiri di detail versi.
