from io import StringIO

from django.core.management import call_command, CommandError
from django.test import TestCase

from personel.models import Ketidakhadiran, Pangkat, Personel


class SeedDemoTests(TestCase):
    def seed(self):
        call_command("seed_demo", stdout=StringIO())

    def test_ulang_mempertahankan_data_dan_perubahan_operator(self):
        pangkat = Pangkat.objects.create(nama="Khusus uji", kelompok="PNS", tingkat=9)
        pengguna = Personel.objects.create(nama="Entri lokal", nip_nrp="0010", pangkat=pangkat)
        self.seed()
        orang = Personel.objects.get(kode_demo="sim-01")
        orang.nama, orang.nip_nrp = "Perubahan pengguna", "0011"
        orang.save()
        bp = Ketidakhadiran.objects.get(kode_demo="periode-33")
        bp.selesai = bp.mulai.replace(year=2027)
        bp.save()
        self.seed()
        self.assertEqual(Personel.objects.filter(kode_demo__isnull=False).count(), 36)
        self.assertEqual(Pangkat.objects.filter(kode_demo__isnull=False).count(), 6)
        self.assertEqual(Ketidakhadiran.objects.count(), 5)
        self.assertEqual(Personel.objects.filter(pindah_mulai__isnull=False).count(), 2)
        self.assertEqual(Ketidakhadiran.objects.filter(jenis="bp").count(), 2)
        self.assertEqual(Personel.objects.get(pk=orang.pk).nip_nrp, "0011")
        self.assertEqual(Personel.objects.get(pk=pengguna.pk).nama, "Entri lokal")
        bp.refresh_from_db()
        self.assertIsNotNone(bp.selesai)

    def test_benturan_identitas_membatalkan_seluruh_seed(self):
        pangkat = Pangkat.objects.create(nama="Lokal", kelompok="PNS", tingkat=9)
        Personel.objects.create(nama="Entri lokal", nip_nrp="000SIM036", pangkat=pangkat)
        with self.assertRaises(CommandError):
            self.seed()
        self.assertEqual(Personel.objects.count(), 1)
        self.assertEqual(Pangkat.objects.count(), 1)
