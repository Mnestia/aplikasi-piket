from io import StringIO

from django.core.management import call_command, CommandError
from django.test import TestCase

from personel.models import Ketidakhadiran, Pangkat, Personel


class SeedDemoTests(TestCase):
    def seed(self):
        keluaran = StringIO()
        call_command("seed_demo", stdout=keluaran)
        return keluaran.getvalue()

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
        self.assertEqual(Personel.objects.get(pk=orang.pk).nama, "Perubahan pengguna")
        self.assertEqual(Personel.objects.get(pk=pengguna.pk).nama, "Entri lokal")
        bp.refresh_from_db()
        self.assertIsNotNone(bp.selesai)

    def test_perbarui_hanya_nama_bawaan_yang_cocok_dengan_nip_nrp(self):
        self.seed()
        nama_baru = dict(Personel.objects.values_list("nip_nrp", "nama"))
        self.assertEqual(len(set(nama_baru.values())), 36)
        self.assertTrue(all(len(nama.split()) >= 2 for nama in nama_baru.values()))
        self.assertFalse(any(nama.startswith("Petugas Simulasi ") for nama in nama_baru.values()))
        self.assertEqual(nama_baru["000SIM001"], "Arga Pradana")
        self.assertEqual(nama_baru["000SIM002"], "Aditya Nugraha")
        self.assertEqual(nama_baru["000SIM036"], "Aditama Laksono")
        for nomor in range(1, 37):
            Personel.objects.filter(nip_nrp=f"000SIM{nomor:03}").update(nama=f"Petugas Simulasi {nomor:02}")

        Personel.objects.filter(nip_nrp="000SIM001").update(kode_demo=None)
        Personel.objects.filter(nip_nrp="000SIM002").update(nama="Nama pilihan operator")
        Personel.objects.filter(nip_nrp="000SIM003").update(nama="Petugas Simulasi 04")
        Personel.objects.filter(nip_nrp="000SIM004").update(nama="petugas simulasi 04")
        Personel.objects.filter(nip_nrp="000SIM005").update(nip_nrp="00123")
        Personel.objects.filter(nip_nrp="000SIM006").update(nama="Nadia Larasati")
        Personel.objects.filter(nip_nrp="000SIM036").update(nama="Maya Kartikasari")
        nama_baru.update({"000SIM002": "Nama pilihan operator", "000SIM003": "Petugas Simulasi 04",
                          "000SIM004": "petugas simulasi 04", "00123": "Petugas Simulasi 05",
                          "000SIM006": "Nadia Larasati"})
        del nama_baru["000SIM005"]

        identitas = Personel.objects.order_by("pk").values_list("pk", "nip_nrp", "kode_demo", "pangkat_id", "pindah_mulai")
        periode = Ketidakhadiran.objects.order_by("pk").values_list()
        sebelum = list(identitas), list(periode)
        for jumlah in (31, 0):
            self.assertIn(f"Nama bawaan lama yang diperbarui: {jumlah}.", self.seed())
            self.assertEqual(dict(Personel.objects.values_list("nip_nrp", "nama")), nama_baru)
            self.assertEqual((list(identitas.all()), list(periode.all())), sebelum)

    def test_benturan_identitas_membatalkan_seluruh_seed(self):
        pangkat = Pangkat.objects.create(nama="Lokal", kelompok="PNS", tingkat=9)
        lama = Personel.objects.create(nama="Petugas Simulasi 01", nip_nrp="000SIM001", pangkat=pangkat)
        Personel.objects.create(nama="Entri lokal", nip_nrp="000SIM036", pangkat=pangkat)
        with self.assertRaises(CommandError):
            self.seed()
        lama.refresh_from_db()
        self.assertEqual(lama.nama, "Petugas Simulasi 01")
        self.assertEqual(Personel.objects.count(), 2)
        self.assertEqual(Pangkat.objects.count(), 1)
