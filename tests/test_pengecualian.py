from datetime import date, datetime, time
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from penjadwalan.data import Histori, Masukan
from penjadwalan.models import PengaturanPiket, VersiJadwal
from personel.ketersediaan import WIB, tersedia_untuk_shift
from personel.models import Ketidakhadiran, Pangkat, Personel


class PengecualianDrafTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser("uji-pilihan")
        pangkat = Pangkat.objects.create(nama="Golongan uji", kelompok="PNS", tingkat=2)
        cls.orang = Personel.objects.create(nama="Andi Contoh", nip_nrp="00001", pangkat=pangkat)
        PengaturanPiket.objects.update(jam_serah_terima=time(7, 30))

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse("catat_absen_draf")
        self.data = {"bulan": "2027-01", "personel": self.orang.pk, "jenis": "dinas",
                     "mulai": "2027-01-10T06:00", "selesai": "2027-01-13T07:30",
                     "tindakan_absen": str(uuid4())}

    def halaman(self):
        return self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-01"})

    def test_filter_batas_bulan_dan_dua_catatan_satu_personel(self):
        def catat(awal, akhir):
            return Ketidakhadiran.objects.create(personel=self.orang, jenis="bp",
                mulai=datetime.fromisoformat(awal).replace(tzinfo=WIB),
                selesai=datetime.fromisoformat(akhir).replace(tzinfo=WIB) if akhir else None)

        catat("2026-12-28T00:00", "2027-01-01T07:30")
        lintas = catat("2027-02-01T06:00", "2027-02-01T07:01")
        catat("2027-02-01T07:30", None)
        bp = catat("2026-12-15T00:00", None)
        halaman = self.halaman()
        daftar = halaman.context["daftar_absen"]
        self.assertEqual([a["id"] for a in daftar], [bp.pk, lintas.pk])
        self.assertContains(halaman, daftar[1]["label"])
        self.assertContains(halaman, "BP terbuka")
        data = {"tindakan": halaman.context["form"]["tindakan"].value(),
                "detik": -1, "sumber": "kosong", "pengecualian": [a["tanda"] for a in daftar]}
        salah = self.client.post(reverse("buat_jadwal"), data)
        self.assertIn("detik", salah.context["form"].errors)
        self.assertEqual(salah.context["daftar_absen"], daftar)

    def test_simpan_ulang_dan_batalkan_dari_draf(self):
        pertama = self.client.post(self.url, self.data)
        self.assertEqual(pertama.status_code, 200)
        pk = pertama.json()["id"]
        self.assertEqual(self.client.post(self.url, self.data).json()["id"], pk)
        self.assertEqual(Ketidakhadiran.objects.count(), 1)
        self.assertContains(self.client.get(reverse("ketidakhadiran")), "Andi Contoh")
        bulan = date(2027, 1, 1)
        daftar = Masukan.saat_ini(bulan, Histori()).tersedia
        for hari in (9, 10, 11, 12):
            self.assertNotIn(self.orang.pk, daftar[bulan.replace(day=hari)])
        self.assertIn(self.orang.pk, daftar[bulan.replace(day=13)])
        url = reverse("batalkan_absen_draf", args=[pk])
        tinjauan = {"bulan": "2027-01", "tanda": self.halaman().context["daftar_absen"][0]["tanda"]}
        for _ in range(2):
            self.assertEqual(self.client.post(url, tinjauan).status_code, 200)
        self.assertTrue(Ketidakhadiran.objects.get(pk=pk).dibatalkan)
        self.assertEqual(self.halaman().context["daftar_absen"], [])
        self.assertIn(self.orang.pk, Masukan.saat_ini(bulan, Histori()).tersedia[bulan.replace(day=9)])
        self.assertTrue(tersedia_untuk_shift(self.orang, datetime(2027, 1, 9, 8, tzinfo=WIB),
                                             datetime(2027, 1, 10, 8, tzinfo=WIB)))
        self.assertEqual(self.client.post(self.url, self.data).status_code, 409)
        self.assertEqual(Ketidakhadiran.objects.count(), 1)

    def test_validasi_bp_periode_dan_izin(self):
        for perubahan in ({"selesai": ""}, {"mulai": "2027-01-16T08:00"},
                          {"mulai": "2027-02-01T07:30", "selesai": "2027-02-02T07:30"}):
            self.assertEqual(self.client.post(self.url, {**self.data, **perubahan}).status_code, 422)
        self.assertFalse(Ketidakhadiran.objects.exists())
        data = {**self.data, "jenis": "bp", "sehari_penuh": "on", "tanggal_awal": "2026-12-30", "selesai": ""}
        self.assertEqual(self.client.post(self.url, data).status_code, 200)
        bp = Ketidakhadiran.objects.get()
        self.assertIsNone(bp.selesai)
        self.assertEqual(bp.mulai.astimezone(WIB), datetime(2026, 12, 30, tzinfo=WIB))
        self.assertEqual(self.client.get(self.url).status_code, 405)
        ketat = Client(enforce_csrf_checks=True)
        ketat.force_login(self.admin)
        self.assertEqual(ketat.post(self.url, data).status_code, 403)
        self.client.force_login(get_user_model().objects.create_user("pembaca", is_staff=True))
        self.assertEqual(self.client.post(self.url, data).status_code, 403)

    def test_batal_lintas_bulan_dan_periode_lain(self):
        pertama = self.client.post(self.url, {**self.data, "jenis": "bp", "selesai": ""}).json()["id"]
        kedua = self.client.post(self.url, {**self.data, "tindakan_absen": uuid4(), "jenis": "cuti",
                                  "mulai": "2027-02-03T06:00", "selesai": "2027-02-05T12:00", "bulan": "2027-02"}).json()["id"]
        url = reverse("batalkan_absen_draf", args=[pertama])
        data = {"bulan": "2027-01", "tanda": self.halaman().context["daftar_absen"][0]["tanda"]}
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {**data, "tanda": "lama"}).status_code, 409)
        ketat = Client(enforce_csrf_checks=True)
        ketat.force_login(self.admin)
        self.assertEqual(ketat.post(url, data).status_code, 403)
        hasil = self.client.post(url, data).json()
        self.assertIn("masih berhalangan", hasil["pesan"])
        self.assertIn("Cuti", hasil["pesan"])
        februari = date(2027, 2, 1)
        daftar = Masukan.saat_ini(februari, Histori()).tersedia
        self.assertIn(self.orang.pk, daftar[februari])
        self.assertNotIn(self.orang.pk, daftar[februari.replace(day=2)])
        self.assertIn(self.orang.pk, daftar[februari.replace(day=6)])
        lain = self.client.get(reverse("jadwal_bulanan"), {"bulan": "2027-02"})
        self.assertEqual([a["id"] for a in lain.context["daftar_absen"]], [kedua])

    def test_perubahan_tab_lain_dan_manipulasi_pilihan(self):
        pk = self.client.post(self.url, self.data).json()["id"]
        halaman = self.halaman()
        data = {"tindakan": halaman.context["form"]["tindakan"].value(), "sumber": "kosong", "detik": 12}
        tanda = halaman.context["daftar_absen"][0]["tanda"]
        buat = reverse("buat_jadwal")
        self.assertContains(self.client.post(buat, data), "Daftar pengecualian berubah")
        self.client.post(reverse("ketidakhadiran_edit", args=[pk]), {**self.data, "selesai": "2027-01-15T07:30"})
        hasil = self.client.post(buat, {**data, "pengecualian": [tanda]})
        self.assertContains(hasil, "Daftar pengecualian berubah")
        self.assertContains(hasil, "15 Jan")
        self.assertFalse(VersiJadwal.objects.exists())
        usang = self.client.post(reverse("batalkan_absen_draf", args=[pk]), {"bulan": "2027-01", "tanda": tanda})
        self.assertEqual(usang.status_code, 409)
        self.assertFalse(Ketidakhadiran.objects.get(pk=pk).dibatalkan)

    def test_izin_baca_izin_draf_dan_izin_pembatalan(self):
        pk = self.client.post(self.url, self.data).json()["id"]
        pembaca = get_user_model().objects.create_user("baca", is_staff=True)
        self.client.force_login(pembaca)
        halaman = self.halaman()
        self.assertContains(halaman, "Andi Contoh")
        self.assertNotContains(halaman, 'class="batalkan-absen"')
        self.assertNotContains(halaman, 'id="tambah-absen"')
        pembaca.user_permissions.add(Permission.objects.get(codename="add_versijadwal"))
        data = {"bulan": "2027-01", "tanda": halaman.context["daftar_absen"][0]["tanda"]}
        url = reverse("batalkan_absen_draf", args=[pk])
        self.assertEqual(self.client.post(url, data).status_code, 403)
        self.assertEqual(self.client.post(reverse("ketidakhadiran_edit", args=[pk]), {**self.data, "dibatalkan":"on"}).status_code, 403)
        pembaca.user_permissions.add(Permission.objects.get(codename="change_ketidakhadiran"))
        self.assertEqual(self.client.post(url, data).status_code, 200)
