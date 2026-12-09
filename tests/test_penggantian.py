from datetime import date, datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from laporan.models import CetakanJadwal, PengaturanDokumen
from penjadwalan.arsip import baca_versi, histori_dari, simpan_versi
from penjadwalan.data import HARI, Histori, Masukan, Rencana, kalender
from penjadwalan.models import RevisiPetugas, VersiJadwal
from penjadwalan.pengesahan import catat_pengesahan, rekam_pemeriksaan
from penjadwalan.ringkasan import beban_personel
from personel.ketersediaan import WIB
from personel.models import Ketidakhadiran, Pangkat, Personel


SABTU = date(2027, 1, 30)
KAMIS = date(2027, 2, 4)


class PenggantianTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser("pencatat-uji")
        tinggi, tengah, rendah = [Pangkat.objects.create(nama=f"Golongan {n}", kelompok="PNS", tingkat=n)
                                  for n in (4, 2, 1)]

        def orang(nama, pangkat):
            return Personel.objects.create(nama=nama, nip_nrp=f"FIK-{Personel.objects.count():03}", pangkat=pangkat)

        cls.budi = orang("Budi", rendah)
        kelompok = {}
        for bulan in (1, 2):
            kelompok[bulan] = [(orang(f"Petugas {bulan}.{j} A", tinggi), orang(f"Petugas {bulan}.{j} B", tengah))
                               for j in range(6)]
        cls.andi, cls.rekan = kelompok[1][5]
        cls.andi.nama = "Andi"
        cls.andi.save()

        lalu = None
        for bulan in (1, 2):
            periode = date(2027, bulan, 1)
            histori = histori_dari(lalu) if lalu else Histori()
            data = Masukan.saat_ini(periode, histori)
            pasangan = [(a.pk, b.pk) for a, b in kelompok[bulan]]
            sabtu = iter(pasangan[1:])
            dasar, wajib = {}, {}
            for d in kalender(periode):
                p = histori.lintas.get(d) or wajib.get(d) or pasangan[0]
                if d.weekday() == 5:
                    p = next(sabtu)
                    wajib[d + 5*HARI] = p
                dasar[d] = p
            tetap = {p for d, p in dasar.items() if d not in histori.lintas}
            v = simpan_versi(data, Rencana(tetap, dasar, dasar.copy(), wajib), 1, lalu,
                             "tersimpan" if lalu else "kosong")
            rekam_pemeriksaan(v)
            catat_pengesahan(v.pk, cls.admin, periode, f"UJI/{bulan}")
            lalu = v
            if bulan == 1:
                cls.jan = v
            else:
                cls.feb = v

    def setUp(self):
        self.client.force_login(self.admin)

    def absen(self, mulai, selesai, orang=None):
        return Ketidakhadiran.objects.create(personel=orang or self.andi, jenis="dinas", mulai=mulai, selesai=selesai)

    def alur(self, url):
        halaman = self.client.get(url)
        self.assertContains(halaman, f'href="{reverse("jadwal_bulanan")}" aria-current="location"')
        pilihan = {"alasan": "Dinas luar kantor"}
        for b in halaman.context["baris"]:
            for k in b["kursi"]:
                self.assertIn(self.budi.pk, [i for i, _, _ in k["pilihan"]])
                beban = [n for _, _, n in k["pilihan"]]
                self.assertEqual(beban, sorted(beban))
                pilihan[k["kunci"]] = self.budi.pk
        hasil = self.client.post(url, pilihan)
        self.assertContains(hasil, "Simpan draf revisi")
        return hasil.context["konfirmasi"]

    def satu(self, versi, tanggal):
        return reverse("ganti_shift", args=[versi.shift.get(tanggal=tanggal).pk, self.andi.pk])

    def pdf(self, v, edisi):
        return self.client.get(reverse("pdf_jadwal", args=[v.pk, edisi]))

    def test_histori_formulir_saat_revisi_sabtu_disahkan(self):
        url = self.satu(self.jan, SABTU)
        revisi = self.client.post(url, {"konfirmasi": self.alur(url)}, follow=True).context["v"]
        halaman = self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-02"})
        self.assertContains(halaman, "Histori: Januari 2027 · versi resmi 1")
        self.assertNotContains(halaman, 'type="file"')
        tindakan_lama = halaman.context["form"]["tindakan"].value()
        rekam_pemeriksaan(revisi)
        catat_pengesahan(revisi.pk, self.admin, SABTU, "UJI/REV")

        buat = reverse("buat_jadwal")
        tinjau = self.client.post(buat, {"tindakan": tindakan_lama, "detik": 18}, follow=True)
        self.assertContains(tinjau, "Tinjau sumber terbaru")
        self.assertContains(tinjau, "Histori: Januari 2027 · versi resmi 2")
        self.assertEqual(VersiJadwal.objects.filter(periode=self.feb.periode).count(), 1)
        tindakan = tinjau.context["form"]["tindakan"].value()
        with patch("penjadwalan.arsip.susun", return_value=baca_versi(self.feb)[1]):
            hasil = self.client.post(buat, {"tindakan": tindakan, "detik": 18}, follow=True)
        baru = hasil.context["v"]
        self.assertEqual(baru.sebelumnya_id, revisi.pk)
        data, rencana = baca_versi(baru)
        self.assertEqual(data.histori.lintas[KAMIS], (self.andi.pk, self.rekan.pk))
        self.assertEqual(rencana.dasar[KAMIS], data.histori.lintas[KAMIS])
        self.assertNotIn(self.budi.pk, data.histori.dasar[SABTU])

    def test_budi_ganti_andi_sabtu_peran_terbalik_dan_pdf_lama(self):
        pdf = self.pdf(self.jan, "disahkan").content
        self.assertTrue(pdf.startswith(b"%PDF-"))
        url = self.satu(self.jan, SABTU)
        token = self.alur(url)
        detail = self.client.post(url, {"konfirmasi": token}, follow=True)
        self.assertContains(detail, f'href="{reverse("jadwal_bulanan")}" aria-current="location"')
        self.assertContains(detail, "Menunggu pengesahan")
        self.assertContains(detail, self.admin.username)
        self.assertContains(detail, "Dinas luar kantor")
        v = detail.context["v"]
        self.assertEqual(v.revisi.asal, self.jan)
        self.assertEqual(self.pdf(v, "disahkan").status_code, 404)
        self.client.post(url, {"konfirmasi": token})
        self.assertEqual(RevisiPetugas.objects.count(), 1)
        self.jan.refresh_from_db()
        self.assertEqual(self.jan.status, "resmi")
        d, r = baca_versi(v)
        self.assertEqual(r.dasar[SABTU], (self.andi.pk, self.rekan.pk))
        self.assertEqual(r.berlaku[SABTU], (self.rekan.pk, self.budi.pk))
        histori = histori_dari(v)
        self.assertEqual(histori, histori_dari(self.jan))
        self.assertEqual(histori.lintas[KAMIS], (self.andi.pk, self.rekan.pk))
        self.assertEqual(baca_versi(self.feb)[1].dasar[KAMIS], r.dasar[SABTU])
        beban = {b["id"]: b for b in beban_personel(d, r)}
        self.assertEqual((beban[self.budi.pk]["sabtu"], beban[self.budi.pk]["sabtu_aktual"]), (0, 1))
        self.assertEqual((beban[self.andi.pk]["sabtu"], beban[self.andi.pk]["sabtu_aktual"]), (1, 0))
        self.assertFalse(rekam_pemeriksaan(v))
        catat_pengesahan(v.pk, self.admin, SABTU, "UJI/REV")
        self.jan.refresh_from_db()
        self.assertEqual(self.jan.status, "arsip")
        self.assertEqual(self.jan.shift.get(tanggal=SABTU).berlaku_pa_id, self.andi.pk)
        PengaturanDokumen.objects.update(judul="Judul baru")
        Personel.objects.filter(pk=self.andi.pk).update(nama="Nama baru")
        self.assertEqual(self.pdf(self.jan, "disahkan").content, pdf)
        self.assertEqual(CetakanJadwal.objects.filter(versi=self.jan, disahkan=True).count(), 1)

    @patch("reportlab.rl_config.pageCompression", 0)
    def test_cetakan_revisi_dan_metadata_sebelum_unduhan_pertama(self):
        url = self.satu(self.jan, SABTU)
        v = self.client.post(url, {"konfirmasi": self.alur(url)}, follow=True).context["v"]
        draf = self.pdf(v, "draf")
        self.assertIn(b"BELUM DISAHKAN", draf.content)
        self.assertIn(b"Revisi menunggu pengesahan", draf.content)
        self.assertIn(b"Keterangan", draf.content)
        self.assertIn(b"Dinas luar", draf.content)
        self.assertEqual(self.pdf(v, "disahkan").status_code, 404)
        PengaturanDokumen.objects.update(kop="Kop simulasi awal", nama_pejabat="Pejabat Contoh",
            pangkat_pejabat="Golongan uji", identitas_pejabat="0009911", keterangan="Lampiran uji")
        self.client.post(reverse("periksa_jadwal", args=[v.pk]))
        sahkan = reverse("catat_pengesahan", args=[v.pk])
        form = {"tanggal": "2027-01-20", "nomor_dokumen": "SIM/007", "tanggal_dokumen": "2027-01-18"}
        self.client.post(sahkan, form)
        arsip = bytes(CetakanJadwal.objects.get(versi=v, disahkan=True).pdf)
        PengaturanDokumen.objects.update(kop="Kop sesudah pengesahan", nama_pejabat="Pejabat Baru")
        self.client.post(sahkan, form)
        resmi = self.pdf(v, "disahkan")
        self.assertEqual(resmi.content, arsip)
        self.assertNotIn(b"Keterangan", resmi.content)
        self.assertNotIn(b"Dinas luar", resmi.content)
        self.assertEqual(resmi.content.count(b"(PA Jaga)"), 31)
        self.assertEqual(resmi.content.count(b"(Anggota)"), 31)
        self.assertIn("v2-disahkan.pdf", resmi["Content-Disposition"])
        for kalimat in (b"Kop simulasi awal", b"Pejabat Contoh", b"Golongan uji", b"0009911", b"Lampiran uji",
                        b"SIM/007", b"18 Januari 2027", b"Budi", b"Daftar Petugas Piket Kantor"):
            self.assertIn(kalimat, arsip)
        self.assertNotIn(b"Kop sesudah pengesahan", arsip)

    def test_cetakan_lama_dan_hak_baca(self):
        arsip = CetakanJadwal.objects.get(versi=self.jan, disahkan=True)
        CetakanJadwal.objects.filter(pk=arsip.pk).update(pdf=b"%PDF-arsip-resmi-lama")
        CetakanJadwal.objects.create(versi=self.jan, disahkan=False, draf_lama=True, pdf=b"%PDF-draf-lama")
        with patch("laporan.pdf.render_pdf", side_effect=AssertionError("Arsip harus langsung diunduh")):
            self.assertEqual(self.pdf(self.jan, "disahkan").content, b"%PDF-arsip-resmi-lama")
            self.assertEqual(self.pdf(self.jan, "draf-lama").content, b"%PDF-draf-lama")
        self.assertNotEqual(self.pdf(self.jan, "draf").content, b"%PDF-draf-lama")
        self.client.force_login(get_user_model().objects.create_user("pembaca-pdf", is_staff=True))
        self.assertEqual(self.pdf(self.jan, "disahkan").status_code, 200)
        self.client.logout()
        for jenis in ("draf", "disahkan", "draf-lama"):
            self.assertEqual(self.pdf(self.jan, jenis).status_code, 302)

    def test_gagal_mencetak_membatalkan_pengesahan(self):
        url = self.satu(self.jan, SABTU)
        v = self.client.post(url, {"konfirmasi": self.alur(url)}, follow=True).context["v"]
        self.assertFalse(rekam_pemeriksaan(v))
        with patch("penjadwalan.pengesahan.render_pdf", side_effect=OSError("Gagal membuat cetakan uji")):
            with self.assertRaises(OSError):
                catat_pengesahan(v.pk, self.admin, SABTU, "")
        self.assertFalse(CetakanJadwal.objects.filter(versi=v, disahkan=True).exists())
        v.refresh_from_db()
        self.jan.refresh_from_db()
        self.assertFalse(hasattr(v, "pengesahan"))
        self.assertEqual((v.status, self.jan.status), ("draf", "resmi"))

    def test_tiga_hari_hanya_satu_shift_mulai_sehari_sebelumnya(self):
        a = self.absen(datetime(2027, 1, 31, 6, tzinfo=WIB), datetime(2027, 2, 3, 6, tzinfo=WIB))
        url = reverse("ganti_rentang", args=[a.pk])
        hasil = self.client.get(url)
        self.assertContains(hasil, "1 shift terdampak")
        self.assertEqual(hasil.context["baris"][0]["shift"].tanggal, SABTU)
        self.assertContains(self.client.get(reverse("ketidakhadiran")), "Peringatan jadwal resmi")
        a.mulai = datetime(2027, 1, 31, 8, tzinfo=WIB)
        a.save()
        self.assertContains(self.client.get(url), "Tidak ada penugasan berlaku")

    def test_kamis_wajib_dan_perubahan_tingkat_yang_berlaku(self):
        url = self.satu(self.feb, KAMIS)
        self.assertContains(self.client.get(url), "tetap bertugas pada Kamis wajib")
        self.absen(datetime(2027, 2, 5, 6, tzinfo=WIB), datetime(2027, 2, 5, 8, tzinfo=WIB))
        Pangkat.objects.filter(pk=self.budi.pangkat_id).update(tingkat=5)
        token = self.alur(url)
        v = self.client.post(url, {"konfirmasi": token}, follow=True).context["v"]
        d, r = baca_versi(v)
        self.assertEqual(r.dasar[KAMIS], (self.andi.pk, self.rekan.pk))
        self.assertEqual(r.berlaku[KAMIS], (self.budi.pk, self.rekan.pk))
        self.assertEqual(d.orang[self.budi.pk]["tingkat"], 1)
        self.assertEqual(r.orang_berlaku(d, KAMIS)[self.budi.pk]["tingkat"], 5)
        self.assertFalse(rekam_pemeriksaan(v))

    def test_rentang_lintas_bulan_atomik_dan_disahkan_berurutan(self):
        a = self.absen(datetime(2027, 1, 30, 8, tzinfo=WIB), datetime(2027, 2, 5, 8, tzinfo=WIB))
        url = reverse("ganti_rentang", args=[a.pk])
        token = self.alur(url)
        def gagal_pada_februari(data, *args, **kwargs):
            if data.bulan.month == 2:
                self.assertTrue(VersiJadwal.objects.filter(periode=self.jan.periode, versi=2).exists())
                raise ValueError("Kesalahan penyimpanan uji")
            return simpan_versi(data, *args, **kwargs)

        with patch("penjadwalan.penggantian.simpan_versi", side_effect=gagal_pada_februari):
            self.assertContains(self.client.post(url, {"konfirmasi": token}), "Kesalahan penyimpanan uji")
        self.assertFalse(RevisiPetugas.objects.exists())
        self.assertEqual(VersiJadwal.objects.count(), 2)
        self.client.post(url, {"konfirmasi": token})
        jan, feb = VersiJadwal.objects.filter(versi=2).order_by("periode")
        self.assertEqual(feb.sebelumnya, jan)
        self.assertTrue(rekam_pemeriksaan(feb))
        for v in [jan, feb]:
            self.assertFalse(rekam_pemeriksaan(v))
            catat_pengesahan(v.pk, self.admin, KAMIS, "")
            v.refresh_from_db()
            self.assertEqual(v.status, "resmi")
        self.assertNotContains(self.client.get(reverse("ketidakhadiran")), "Peringatan jadwal resmi")

    def test_kandidat_setingkat_absen_dan_pratinjau_kedaluwarsa(self):
        url = self.satu(self.jan, SABTU)
        token = self.alur(url)
        mulai = datetime(2027, 1, 31, 7, tzinfo=WIB)
        for orang in Personel.objects.exclude(pk__in=[self.andi.pk, self.rekan.pk]).exclude(pangkat=self.rekan.pangkat):
            self.absen(mulai, mulai + HARI, orang)
        self.assertContains(self.client.get(url), "Tidak ada kandidat valid")
        self.assertContains(self.client.post(url, {"konfirmasi": token}), "pilih pengganti")
        self.assertEqual(VersiJadwal.objects.count(), 2)
        self.assertFalse(RevisiPetugas.objects.exists())

    def test_dua_kursi_menolak_orang_yang_sama_dan_memeriksa_pasangan_gabungan(self):
        mulai = datetime(2027, 1, 30, 8, tzinfo=WIB)
        for orang in (self.andi, self.rekan):
            self.absen(mulai, mulai + HARI, orang)
        url = self.satu(self.jan, SABTU)
        kursi = self.client.get(url).context["baris"][0]["kursi"]
        self.assertEqual(len(kursi), 2)
        pilihan = {k["kunci"]: self.budi.pk for k in kursi}
        pilihan["alasan"] = "Kedua petugas dinas"
        self.assertContains(self.client.post(url, pilihan), "tingkat pangkat berbeda")
        pengganti_baru = Personel.objects.create(nama="Petugas tambahan", pangkat=self.andi.pangkat, nip_nrp="FIK-BARU")
        pilihan[kursi[1]["kunci"]] = pengganti_baru.pk
        pratinjau = self.client.post(url, pilihan)
        v = self.client.post(url, {"konfirmasi": pratinjau.context["konfirmasi"]}, follow=True).context["v"]
        d, r = baca_versi(v)
        self.assertEqual(r.berlaku[SABTU], (pengganti_baru.pk, self.budi.pk))
        self.assertEqual(r.dasar[SABTU], (self.andi.pk, self.rekan.pk))
        self.assertEqual(d.orang[pengganti_baru.pk]["nama_personel"], pengganti_baru.nama)

    def test_pratinjau_ulang_jika_pangkat_pengganti_berubah(self):
        url = self.satu(self.jan, SABTU)
        token = self.alur(url)
        Pangkat.objects.filter(pk=self.budi.pangkat_id).update(tingkat=6)
        self.assertContains(self.client.post(url, {"konfirmasi": token}), "Rincian petugas berubah")
        self.assertFalse(RevisiPetugas.objects.exists())

    def test_otorisasi_dan_csrf(self):
        url = self.satu(self.jan, SABTU)
        staf = get_user_model().objects.create_user("pembaca-uji", is_staff=True)
        self.client.force_login(staf)
        self.assertEqual(self.client.get(url).status_code, 403)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        self.assertEqual(csrf.post(url).status_code, 403)
