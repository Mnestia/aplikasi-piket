from datetime import date, time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from laporan.models import PengaturanDokumen
from penjadwalan.models import PengaturanPiket
from personel.ketersediaan import tersedia_untuk_shift
from personel.models import Ketidakhadiran, Pangkat, Personel
from .test_ketersediaan import waktu


class OperatorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_user(username="operator-uji", is_staff=True)
        cls.pangkat = Pangkat.objects.create(nama="Uji", kelompok="PNS", tingkat=3)

    def test_halaman_dan_post_memerlukan_staf(self):
        biasa = get_user_model().objects.create_user(username="pengguna-uji")
        for akun in [None, biasa]:
            if akun:
                self.client.force_login(akun)
            for halaman in ["personel", "pangkat", "ketidakhadiran"]:
                for alamat in [reverse(halaman), reverse(halaman + "_tambah"), reverse(halaman + "_edit", args=[1])]:
                    for metode in [self.client.get, self.client.post]:
                        with self.subTest(akun=akun, url=alamat, metode=metode.__name__):
                            self.assertRedirects(metode(alamat), reverse("admin:login") + "?next=" + alamat,
                                                 fetch_redirect_response=False)
        self.assertFalse(Personel.objects.exists())

    def test_csrf_wajib_bagi_staf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(reverse("pangkat_tambah"), {}).status_code, 403)

    def test_alur_personel_bp_dan_cek_shift(self):
        self.admin.user_permissions.add(*Permission.objects.filter(codename__in=["add_ketidakhadiran", "change_ketidakhadiran"]))
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.post(reverse("personel_tambah"), {
            "nama": "Contoh Uji", "nip_nrp": "000123", "pangkat": self.pangkat.pk,
        }), reverse("personel"))
        orang = Personel.objects.get(nip_nrp="000123")
        data = {"personel": orang.pk, "jenis": "bp", "mulai": "2026-12-01T09:00"}
        self.assertRedirects(self.client.post(reverse("ketidakhadiran_tambah"), data), reverse("ketidakhadiran"))
        edit = reverse("personel_edit", args=[orang.pk])
        self.assertContains(self.client.get(edit, {"tanggal": "2026-12-03"}), "<strong>Tidak tersedia</strong>", html=True)
        bp = orang.ketidakhadiran.get()
        data["selesai"] = "2026-12-03T08:00"
        self.assertRedirects(self.client.post(reverse("ketidakhadiran_edit", args=[bp.pk]), data), reverse("ketidakhadiran"))
        self.assertContains(self.client.get(edit, {"tanggal": "2026-12-03"}), "<strong>Tersedia</strong>", html=True)
        self.assertTrue(tersedia_untuk_shift(orang, waktu(3), waktu(4)))

    def test_pencarian_dan_status_pada_waktu_acuan(self):
        self.client.force_login(self.admin)
        orang = Personel.objects.create(nama="Petugas Uji", nip_nrp="000123", pangkat=self.pangkat)
        Personel.objects.create(nama="Sudah Pindah", nip_nrp="000124", pangkat=self.pangkat, pindah_mulai=date(2026, 12, 2))
        Ketidakhadiran.objects.create(personel=orang, jenis="bp", mulai=waktu(2), selesai=waktu(3))
        for saat, status, cari, jumlah in [
            (waktu(2), "Berhalangan", "000123", 1), (waktu(2), "Tersedia", "Petugas", 0),
            (waktu(3), "Tersedia", "petugas", 1), (waktu(3), "Pindah tugas", "00012", 1),
        ]:
            with patch("personel.views.timezone.now", return_value=saat):
                hasil = self.client.get(reverse("personel"), {"q": cari, "status": status})
                self.assertEqual(len(hasil.context["baris"]), jumlah)

    def test_nip_nrp_unik_dan_edit_personel_mempertahankan_riwayat(self):
        self.client.force_login(self.admin)
        orang = Personel.objects.create(nama="Lama", nip_nrp="0007", pangkat=self.pangkat)
        periode = Ketidakhadiran.objects.create(personel=orang, jenis="cuti", mulai=waktu(1), selesai=waktu(2))
        data = {"nama": "Baru", "nip_nrp": "0007", "pangkat": self.pangkat.pk}
        duplikat = self.client.post(reverse("personel_tambah"), data)
        self.assertIn("nip_nrp", duplikat.context["form"].errors)
        self.assertEqual(Personel.objects.count(), 1)
        data["pindah_mulai"] = "2026-12-10"
        self.assertRedirects(self.client.post(reverse("personel_edit", args=[orang.pk]), data), reverse("personel"))
        orang.refresh_from_db()
        self.assertEqual(orang.nama, "Baru")
        self.assertEqual(orang.nip_nrp, "0007")
        self.assertEqual(orang.pindah_mulai, date(2026, 12, 10))
        self.assertEqual(orang.ketidakhadiran.get().pk, periode.pk)

    def test_pengaturan_awal_dan_perubahan_jam(self):
        pengaturan = PengaturanPiket.objects.get()
        self.assertEqual(pengaturan.jam_serah_terima, time(8))
        self.assertIn("Kapussiber", PengaturanDokumen.objects.get().pejabat_pengesah)
        pengaturan.jam_serah_terima = time(7, 30)
        pengaturan.save()
        self.client.force_login(self.admin)
        orang = Personel.objects.create(nama="Contoh", nip_nrp="0123", pangkat=self.pangkat)
        halaman = self.client.get(reverse("personel_edit", args=[orang.pk]), {"tanggal": "2026-12-03"})
        self.assertContains(halaman, "3 Desember 2026, 07.30 sampai 4 Desember 2026, 07.30 WIB")
