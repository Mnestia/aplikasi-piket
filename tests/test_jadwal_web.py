import json
from datetime import date, datetime
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from personel.ketersediaan import WIB
from personel.models import Ketidakhadiran
from penjadwalan.arsip import baca_versi, buat_versi, histori_dari
from penjadwalan.models import HariLibur, Pengesahan, RevisiPetugas, VersiJadwal
from penjadwalan.solver import TidakAdaSolusi, WaktuHabis

JAN = date(2027, 1, 1)
FEB = date(2027, 2, 1)


class JadwalWebTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.admin = get_user_model().objects.create_superuser("admin-uji")
        cls.jan = buat_versi(JAN, 18, tanpa=True)
        sabtu = cls.jan.shift.get(tanggal=date(2027, 1, 30))
        Ketidakhadiran.objects.create(personel_id=sabtu.dasar_pa_id, jenis="cuti",
                                      mulai=datetime(2027, 2, 5, 6, tzinfo=WIB),
                                      selesai=datetime(2027, 2, 5, 10, tzinfo=WIB))
        with override_settings(MODE_SIMULASI=True):
            cls.feb = buat_versi(FEB, 18, histori_draf=1)

    def setUp(self):
        self.client.force_login(self.admin)

    def periksa(self, v):
        return self.client.post(reverse("periksa_jadwal", args=[v.pk]), follow=True)

    def sahkan(self, v):
        return self.client.post(reverse("catat_pengesahan", args=[v.pk]),
                                {"tanggal": "2027-01-01", "referensi": "SIM/04"}, follow=True)

    def formulir(self, bulan):
        halaman = self.client.get(reverse("jadwal_bulanan"), {"bulan": bulan})
        return {"tindakan": halaman.context["form"]["tindakan"].value(), "detik": 18,
                "pengecualian": [a["tanda"] for a in halaman.context["daftar_absen"]]}

    def dashboard_pada(self, jam, menit):
        with patch("penjadwalan.operator.now", return_value=datetime(2027, 2, 1, jam, menit, tzinfo=WIB)):
            return self.client.get(reverse("dashboard"))

    def test_dashboard_kosong_dan_peralihan_bulan(self):
        kosong = self.dashboard_pada(7, 59)
        self.assertContains(kosong, "Belum ada jadwal disahkan", count=2)
        self.assertContains(kosong, "Draf tersedia", count=2)
        for v in (self.jan, self.feb):
            self.periksa(v)
            self.sahkan(v)
        for jam, menit, tanggal, v in [(7, 59, date(2027, 1, 31), self.jan), (8, 0, FEB, self.feb)]:
            giliran = self.dashboard_pada(jam, menit).context["giliran"]
            self.assertEqual(giliran[0]["mulai"].date(), tanggal)
            self.assertEqual(giliran[0]["selesai"], giliran[1]["mulai"])
            self.assertEqual(giliran[0]["resmi"], v)
            shift = v.shift.get(tanggal=tanggal)
            self.assertEqual(giliran[0]["pa"], v.personel[str(shift.berlaku_pa_id)])
            self.assertEqual(giliran[0]["anggota"], v.personel[str(shift.berlaku_anggota_id)])

    def test_buat_periksa_sahkan_dan_pengiriman_ulang(self):
        self.periksa(self.jan)
        self.sahkan(self.jan)
        # Versi baru disusun menggunakan layanan Tahap 3 melalui POST browser.
        data = {**self.formulir("2027-01"), "sumber": "kosong"}
        baru = self.client.post(reverse("buat_jadwal"), data, follow=True)
        self.assertContains(baru, "Jadwal sah ditemukan")
        v2 = baru.context["v"]
        self.assertEqual(v2.versi, 2)
        self.assertRedirects(self.client.post(reverse("buat_jadwal"), data), reverse("detail_jadwal", args=[v2.pk]))
        self.assertEqual(VersiJadwal.objects.filter(periode=JAN).count(), 2)
        self.assertEqual(self.dashboard_pada(7, 59).context["giliran"][0]["resmi"], self.jan)
        self.sahkan(v2)
        self.assertFalse(Pengesahan.objects.filter(versi=v2).exists())
        self.assertContains(self.periksa(v2), "Catat Pengesahan")
        self.sahkan(v2)
        self.sahkan(v2)
        self.assertEqual(Pengesahan.objects.filter(versi=v2, pencatat=self.admin, referensi="SIM/04").count(), 1)
        self.jan.refresh_from_db()
        self.assertEqual(self.jan.status, "arsip")
        self.assertTrue(Pengesahan.objects.filter(versi=self.jan).exists())
        self.assertEqual(self.dashboard_pada(7, 59).context["giliran"][0]["resmi"], v2)
        form = {**self.formulir("2027-01"), "sumber": "kosong"}
        with patch("penjadwalan.arsip.susun", return_value=baca_versi(v2)[1]):
            self.client.post(reverse("buat_jadwal"), form)
        sumber = self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-02"}).context["sumber_resmi"]
        self.assertEqual(sumber, v2)

    def test_konflik_baru_memblokir_pengesahan_dan_memperingatkan_versi_resmi(self):
        self.periksa(self.jan)
        s = self.jan.shift.get(tanggal=JAN)
        absen = Ketidakhadiran.objects.create(personel_id=s.berlaku_pa_id, jenis="cuti",
                                              mulai=datetime(2027, 1, 2, 6, tzinfo=WIB),
                                              selesai=datetime(2027, 1, 2, 8, tzinfo=WIB))
        hasil = self.sahkan(self.jan)
        self.assertContains(hasil, "Pengesahan dibatalkan")
        self.assertContains(hasil, f"2027-01-01: {s.berlaku_pa.nama}")
        self.assertFalse(Pengesahan.objects.exists())
        absen.delete()
        self.periksa(self.jan)
        self.sahkan(self.jan)
        absen.pk = None
        absen.save()
        self.assertContains(self.dashboard_pada(7, 59), "Peringatan jadwal resmi")

    def test_cek_histori_resmi_yang_berganti(self):
        self.periksa(self.jan)
        self.sahkan(self.jan)
        self.periksa(self.feb)
        with patch("penjadwalan.arsip.susun", return_value=baca_versi(self.jan)[1]):
            revisi = buat_versi(JAN, 10, tanpa=True, versi_baru=True)
        self.periksa(revisi)
        self.sahkan(revisi)
        hasil = self.sahkan(self.feb)
        self.assertContains(hasil, "Versi resmi aktif adalah v2")
        self.assertFalse(Pengesahan.objects.filter(versi=self.feb).exists())
        self.assertEqual(self.feb.sebelumnya_id, self.jan.pk)

    def test_formulir_histori_dan_kamis_bawaan(self):
        halaman = self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-02"})
        self.assertContains(halaman, "Jadwal Januari 2027 belum disahkan")
        self.assertNotContains(halaman, 'id="form-draf"')
        with override_settings(MODE_SIMULASI=True):
            with patch("penjadwalan.arsip.susun", return_value=baca_versi(self.jan)[1]):
                revisi = buat_versi(JAN, 10, tanpa=True, versi_baru=True)
            RevisiPetugas.objects.create(versi=revisi, asal=self.jan, pencatat=self.admin)
            halaman = self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-02"})
            self.assertContains(halaman, "Mode simulasi")
            self.assertContains(halaman, "Gunakan draf v1 untuk simulasi")
            self.assertNotContains(halaman, "Gunakan draf v2 untuk simulasi")
            with self.assertRaisesRegex(ValueError, "tidak tersedia"):
                buat_versi(FEB, 10, versi_baru=True, histori_draf=revisi.versi)
            kosong = self.client.post(reverse("buat_jadwal"), self.formulir("2027-02"))
            self.assertTrue(kosong.context["form"].errors.get("sumber"))
        HariLibur.objects.create(tanggal=FEB, nama="Libur fiktif")
        hasil = self.client.get(reverse("detail_jadwal", args=[self.feb.pk]))
        self.assertContains(hasil, "Hari libur · Libur fiktif")
        self.assertContains(hasil, "Kamis bawaan dari 30/01")
        self.assertContains(hasil, "Pasangan berlaku")
        s = self.feb.shift.get(tanggal=date(2027, 2, 4))
        kamis = next(b for b in hasil.context["baris"] if b["tanggal"] == s.tanggal)
        self.assertTrue(kamis["beda"])
        for label, i in [("dasar_pa", s.dasar_pa_id), ("dasar_anggota", s.dasar_anggota_id),
                         ("pa", s.berlaku_pa_id), ("anggota", s.berlaku_anggota_id)]:
            self.assertEqual(kamis[label], self.feb.personel[str(i)])
        self.assertEqual(sum(b["aktual"] for b in hasil.context["beban"]), 56)

    def test_snapshot_pengecualian_tetap_setelah_cuti_kamis_dibatalkan(self):
        sabtu = self.jan.shift.get(tanggal=date(2027, 1, 30))
        cuti = Ketidakhadiran.objects.get(personel_id=sabtu.dasar_pa_id, mulai__year=2027, jenis="cuti")
        halaman = self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-02"})
        tanda = next(a["tanda"] for a in halaman.context["daftar_absen"] if a["id"] == cuti.pk)
        self.client.post(reverse("batalkan_absen_draf", args=[cuti.pk]), {"tanda": tanda, "bulan": "2027-02"})
        cuti.refresh_from_db()
        self.assertTrue(cuti.dibatalkan)
        versi = VersiJadwal.objects.get(pk=self.feb.pk)
        self.assertIn(cuti.snapshot(), versi.personel[str(cuti.personel_id)]["ketidakhadiran"])
        shift = versi.shift.get(tanggal=date(2027, 2, 4))
        self.assertEqual(shift.dasar_pa_id, cuti.personel_id)
        self.assertNotIn(cuti.personel_id, (shift.berlaku_pa_id, shift.berlaku_anggota_id))
        detail = self.client.get(reverse("detail_jadwal", args=[versi.pk]))
        self.assertContains(detail, "Pengecualian saat penyusunan")
        self.assertContains(detail, "5 Feb 2027, 06.00")

    def test_impor_json_dari_formulir_bulan_awal(self):
        kode = {int(i): p["nip_nrp"] for i, p in self.jan.personel.items()}
        histori = histori_dari(self.jan)
        berkas = json.dumps(histori.ringkasan(JAN, kode)).encode()
        rencana = baca_versi(self.feb)[1]
        self.feb.delete()
        self.jan.delete()
        data = {**self.formulir("2027-02"), "sumber": "ringkasan"}
        url = reverse("buat_jadwal")
        self.assertContains(self.client.post(url, data), "Pilih berkas JSON")
        data["berkas"] = SimpleUploadedFile("januari.json", berkas, content_type="application/json")
        with patch("penjadwalan.arsip.susun", return_value=rencana):
            hasil = self.client.post(url, data, follow=True)
        versi = hasil.context["v"]
        self.assertEqual(versi.sumber_histori, "ringkasan")
        self.assertIsNone(versi.sebelumnya_id)
        self.assertEqual(baca_versi(versi)[0].histori, histori)

    def test_formulir_histori_desember_untuk_januari(self):
        daftar, buat = reverse("jadwal_bulanan"), reverse("buat_jadwal")
        januari_lama = self.formulir("2027-01")
        desember = self.formulir("2026-12")
        awal = self.client.post(buat, desember)
        self.assertTrue(awal.context["form"].errors.get("sumber"))
        self.assertNotContains(awal, "Pilih berkas JSON")
        awal = self.client.post(buat, {**desember, "sumber": "kosong"}, follow=True)
        resmi = awal.context["v"]
        self.assertEqual(resmi.sumber_histori, "kosong")
        self.periksa(resmi)
        self.sahkan(resmi)
        jumlah = VersiJadwal.objects.filter(periode=JAN).count()
        hasil = self.client.post(buat, {**januari_lama, "sumber": "kosong"}, follow=True)
        self.assertContains(hasil, "Tinjau sumber terbaru")
        self.assertContains(hasil, "Histori: Desember 2026 · versi resmi 1")
        self.assertNotContains(hasil, 'name="sumber"')
        self.assertNotContains(hasil, 'type="file"')
        self.assertEqual(VersiJadwal.objects.filter(periode=JAN).count(), jumlah)
        hasil = self.client.post(buat, self.formulir("2027-01"), follow=True)
        baru = hasil.context["v"]
        self.assertEqual(baru.sebelumnya_id, resmi.pk)
        self.assertEqual(baca_versi(baru)[0].histori, histori_dari(resmi))
        # Desember yang resmi tidak dapat menggantikan histori Februari untuk Maret.
        self.assertContains(self.client.get(daftar, {"bulan": "2027-03"}), "Februari 2027 belum disahkan")

    def test_akses_post_csrf_dan_hasil_solver(self):
        data = {**self.formulir("2027-01"), "sumber": "kosong"}
        for exc, teks in [(TidakAdaSolusi("Dua tingkat diperlukan."), "Terbukti tidak ada solusi"),
                          (WaktuHabis("Batas waktu tercapai sebelum solusi sah ditemukan."), "Batas waktu tercapai")]:
            with patch("penjadwalan.arsip.susun", side_effect=exc):
                self.assertContains(self.client.post(reverse("buat_jadwal"), data), teks)
        self.assertEqual(VersiJadwal.objects.count(), 2)
        ketat = Client(enforce_csrf_checks=True)
        ketat.force_login(self.admin)
        staf = get_user_model().objects.create_user("pembaca", is_staff=True)
        for url in (reverse("buat_jadwal"), reverse("periksa_jadwal", args=[self.jan.pk]),
                    reverse("catat_pengesahan", args=[self.jan.pk])):
            self.client.force_login(self.admin)
            self.assertEqual(self.client.get(url).status_code, 405)
            self.assertEqual(ketat.post(url).status_code, 403)
            self.client.force_login(staf)
            self.assertEqual(self.client.post(url).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
