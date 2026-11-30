from datetime import date, datetime, time, timezone

from django.test import TestCase

from personel.forms import KetidakhadiranForm
from personel.ketersediaan import WIB, tersedia_untuk_shift
from personel.models import Ketidakhadiran, Pangkat, Personel


def waktu(hari, jam=8):
    return datetime(2026, 12, hari, jam, tzinfo=WIB)


class KetersediaanTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        pangkat = Pangkat.objects.create(nama="Uji", kelompok="TNI", tingkat=2)
        cls.orang = Personel.objects.create(nama="Personel Uji", nip_nrp="000012", pangkat=pangkat)

    def test_irisan_shift_lintas_tengah_malam(self):
        for awal, akhir, tersedia in [
            (waktu(3), waktu(4), True), (waktu(3), waktu(4, 9), False),
            (waktu(5, 6), waktu(5, 7), False), (waktu(5), waktu(6), True),
            (waktu(3), waktu(6), False),
        ]:
            with self.subTest(awal=awal, akhir=akhir):
                entri = Ketidakhadiran.objects.create(personel=self.orang, jenis="cuti", mulai=awal, selesai=akhir)
                self.assertEqual(tersedia_untuk_shift(self.orang, waktu(4), waktu(5)), tersedia)
                entri.delete()

    def test_bp_terbuka_lalu_kembali(self):
        bp = Ketidakhadiran.objects.create(personel=self.orang, jenis="bp", mulai=waktu(2))
        self.assertTrue(tersedia_untuk_shift(self.orang, waktu(1), waktu(2)))
        self.assertFalse(tersedia_untuk_shift(self.orang, waktu(4), waktu(5)))
        bp.selesai = waktu(4)
        bp.save()
        self.assertTrue(tersedia_untuk_shift(self.orang, waktu(4), waktu(5)))

    def test_pindah_efektif_tengah_malam_wib(self):
        self.orang.pindah_mulai = date(2026, 12, 5)
        self.orang.save()
        batas = waktu(5, 0).astimezone(timezone.utc)
        self.assertTrue(tersedia_untuk_shift(self.orang, waktu(4), batas))
        self.assertFalse(tersedia_untuk_shift(self.orang, waktu(4), waktu(5)))
        self.assertFalse(tersedia_untuk_shift(self.orang, batas, waktu(5)))
        self.assertTrue(Personel.objects.filter(pk=self.orang.pk).exists())

    def test_tolak_rentang_shift_tidak_valid(self):
        for mulai, selesai in [(waktu(4), waktu(4)), (waktu(5), waktu(4)), (waktu(4).replace(tzinfo=None), waktu(5)), (None, waktu(5))]:
            with self.subTest(mulai=mulai, selesai=selesai), self.assertRaises(ValueError):
                tersedia_untuk_shift(self.orang, mulai, selesai)

    def test_sehari_penuh_meliputi_tanggal_terakhir(self):
        data = {"personel": self.orang.pk, "jenis": "cuti", "sehari_penuh": "on",
                "tanggal_awal": "2026-11-30", "tanggal_akhir": "2026-12-01"}
        form = KetidakhadiranForm(data)
        self.assertTrue(form.is_valid(), form.errors)
        periode = form.save()
        self.assertEqual(periode.mulai.astimezone(WIB).time(), time.min)
        self.assertEqual(periode.selesai, waktu(2, 0))
        self.assertEqual(KetidakhadiranForm(instance=periode).initial["tanggal_akhir"], date(2026, 12, 1))
        self.assertFalse(tersedia_untuk_shift(self.orang, waktu(1), waktu(2)))
        self.assertTrue(tersedia_untuk_shift(self.orang, waktu(2, 0), waktu(2)))
        for akhir in ["2026-11-29", ""]:
            self.assertFalse(KetidakhadiranForm({**data, "tanggal_akhir": akhir}).is_valid())

    def test_akhir_wajib_dan_urutan_waktu(self):
        data = {"personel": self.orang.pk, "jenis": "pendidikan", "mulai": "2026-12-04T08:00"}
        for akhir in ["", "2026-12-04T07:59", data["mulai"]]:
            self.assertFalse(KetidakhadiranForm({**data, "selesai": akhir}).is_valid())

    def test_salinan_pangkat_independen_dari_master(self):
        pangkat = self.orang.pangkat
        salinan = pangkat.snapshot()
        pangkat.nama, pangkat.kelompok, pangkat.tingkat = "Baru", "PNS", 4
        pangkat.save()
        self.assertEqual(salinan, {"nama": "Uji", "kelompok": "TNI", "tingkat": 2})
