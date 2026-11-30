from copy import deepcopy
from datetime import date, datetime, time
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings

from personel.ketersediaan import WIB, tersedia_untuk_shift
from personel.models import Ketidakhadiran, Pangkat, Personel
from penjadwalan.arsip import baca_versi, buat_versi, histori_dari
from penjadwalan.data import HARI, Histori, Masukan, kalender
from penjadwalan.models import HariLibur, KewajibanKamis, Shift, VersiJadwal
from penjadwalan.solver import pilihan_dasar, susun, TidakAdaSolusi, WaktuHabis
from penjadwalan.validasi import pelanggaran

JAN = date(2027, 1, 1)
FEB = date(2027, 2, 1)
SABTU = date(2027, 1, 30)
KAMIS = date(2027, 2, 4)


@override_settings(MODE_SIMULASI=True)
class DuaBulanTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        HariLibur.objects.create(tanggal=JAN, nama="Libur simulasi")
        cls.jan = buat_versi(JAN, 18, tanpa=True)
        data, r = baca_versi(cls.jan)
        cls.pa, cls.anggota = r.dasar[SABTU]
        semua_sabtu = {i for d, p in r.dasar.items() if d.weekday() == 5 for i in p}
        # Wakili revisi Sabtu tanpa membuat fitur operator penggantian.
        cls.pengganti = next(i for i in sorted(data.tersedia[SABTU] - semua_sabtu)
                             if data.orang[i]["tingkat"] != data.orang[cls.anggota]["tingkat"])
        pa, anggota = data.peran((cls.pengganti, cls.anggota))
        cls.jan.shift.filter(tanggal=SABTU).update(berlaku_pa_id=pa, berlaku_anggota_id=anggota,
                                                  alasan="Contoh revisi Sabtu untuk pengujian.")
        Ketidakhadiran.objects.create(personel_id=cls.pa, jenis="cuti",
                                     mulai=datetime(2027, 2, 5, 6, tzinfo=WIB),
                                     selesai=datetime(2027, 2, 5, 9, tzinfo=WIB))
        cls.feb = buat_versi(FEB, 18, histori_draf=cls.jan.versi)

    def test_seluruh_tanggal_peran_dan_ketersediaan_sepanjang_shift(self):
        for versi in (self.jan, self.feb):
            data, r = baca_versi(versi)
            self.assertEqual(pelanggaran(data, r, arsip=True), [])
            self.assertEqual(set(r.berlaku), set(kalender(versi.periode)))
            for tanggal, (pa, anggota) in r.berlaku.items():
                self.assertGreater(data.orang[pa]["tingkat"], data.orang[anggota]["tingkat"])
                mulai = datetime.combine(tanggal, data.jam, WIB)
                for i in (pa, anggota):
                    self.assertTrue(tersedia_untuk_shift(Personel.objects.get(pk=i), mulai, mulai + HARI))

    def test_lintas_bulan_memakai_sabtu_dasar_bukan_pengganti(self):
        data, r = baca_versi(self.feb)
        _, jan = baca_versi(self.jan)
        self.assertNotIn(self.pengganti, r.dasar[KAMIS])
        self.assertIn(self.pengganti, jan.berlaku[SABTU])
        self.assertEqual(jan.dasar[SABTU], r.dasar[KAMIS])
        self.assertEqual(jan.kewajiban[KAMIS], data.histori.lintas[KAMIS])
        self.assertEqual(set(r.dasar[KAMIS]) & set(r.berlaku[KAMIS]), {self.anggota})
        self.assertTrue(self.feb.shift.get(tanggal=KAMIS).alasan)
        for t in range(1, 5):
            self.assertTrue(set((jan.dasar | r.dasar)[SABTU + t * HARI]).isdisjoint(jan.dasar[SABTU]))
        for p in r.pasangan:
            self.assertNotEqual(set(p), set(jan.dasar[SABTU]))
        for d, p in r.dasar.items():
            if d.weekday() == 5:
                self.assertTrue(set(p).isdisjoint(jan.dasar[SABTU]))
            if d != KAMIS:
                self.assertIn(p, r.pasangan)
                for i in p:
                    self.assertFalse(any(i in q and d.day == t.day for t, q in jan.dasar.items()))
        self.assertTrue({frozenset(p) for p in r.pasangan}.isdisjoint(frozenset(p) for p in jan.pasangan))
        # Pengganti Sabtu boleh menjadi kandidat Sabtu berikutnya jika aturan lain cocok.
        opsi = pilihan_dasar(data)
        self.assertTrue(any(self.pengganti in p for d in opsi if d.weekday() == 5 for p in opsi[d]))

    def test_pengecualian_nomor_tanggal_hanya_pada_kamis_bawaan(self):
        data, r = baca_versi(self.feb)
        data.histori.dasar[JAN.replace(day=KAMIS.day)] = r.dasar[KAMIS]
        self.assertEqual(pelanggaran(data, r), [])
        r.dasar[FEB] = data.histori.dasar[JAN]
        self.assertTrue(any("nomor tanggal" in x for x in pelanggaran(data, r)))

    def test_riwayat_tetap_setelah_promosi_dan_pengubahan_urutan(self):
        def laporan():
            teks = StringIO()
            call_command("periksa_jadwal", "2027-02", "--versi", "1", "--rincian", stdout=teks)
            return teks.getvalue()
        sebelum = laporan()
        orang = Personel.objects.get(pk=self.pa)
        pangkat_lama = orang.pangkat
        orang.pangkat = Pangkat.objects.create(nama="Golongan baru", tingkat=50, kelompok="PNS")
        orang.nama, orang.nip_nrp = "Nama baru", "000BARU"
        orang.save()
        pangkat_lama.tingkat, pangkat_lama.nama = 60, "Nama pangkat baru"
        pangkat_lama.save()
        self.assertEqual(sebelum, laporan())
        baru = Masukan.saat_ini(FEB, histori_dari(self.jan))
        self.assertEqual(baru.orang[self.pa]["tingkat"], 50)
        self.assertEqual(baru.orang[self.pa]["nama_personel"], "Nama baru")

    def test_audit_mendeteksi_rotasi_tanggal_sabtu_dan_formasi(self):
        data, r = baca_versi(self.feb)
        sabtu = [d for d in r.dasar if d.weekday() == 5]
        asli = deepcopy(r)
        r.dasar[sabtu[1]] = r.dasar[sabtu[0]]
        self.assertTrue(any("Sabtu beruntun" in x for x in pelanggaran(data, r)))
        r = deepcopy(asli)
        r.pasangan.add(next(iter(data.histori.pasangan))[::-1])
        self.assertTrue(any("mengulang bulan" in x for x in pelanggaran(data, r)))
        r = deepcopy(asli)
        r.dasar[FEB] = data.histori.dasar[JAN]
        self.assertTrue(any("nomor tanggal" in x for x in pelanggaran(data, r)))
        r = deepcopy(asli)
        pa = r.berlaku[FEB][0]
        sama = next(i for i in data.orang if i != pa and data.orang[i]["tingkat"] == data.orang[pa]["tingkat"])
        r.berlaku[FEB] = (pa, sama)
        self.assertTrue(any("urutan PA" in x for x in pelanggaran(data, r)))
        r = deepcopy(asli)
        r.dasar[FEB] = r.dasar[KAMIS]
        self.assertTrue(any("Minggu–Rabu" in x for x in pelanggaran(data, r)))

    def test_impor_ringkasan_lengkap_dan_kewajiban_yang_hilang(self):
        kode = {int(i): p["nip_nrp"] for i, p in self.jan.personel.items()}
        ringkasan = histori_dari(self.jan).ringkasan(JAN, kode)
        sebelumnya = baca_versi(self.feb)[1]
        self.feb.delete()
        self.jan.delete()
        with self.assertRaisesRegex(ValueError, "kewajiban Kamis"):
            buat_versi(FEB, 10, ringkasan={**ringkasan, "kamis_lintas": {}})
        with self.assertRaisesRegex(ValueError, "semua tanggal"):
            buat_versi(FEB, 10, ringkasan={**ringkasan, "dasar": {}})
        with patch("penjadwalan.arsip.susun", return_value=sebelumnya):
            versi = buat_versi(FEB, 10, ringkasan=ringkasan)
        self.assertEqual(versi.sumber_histori, "ringkasan")
        self.assertEqual(baca_versi(versi)[0].histori.lintas[KAMIS], (self.pa, self.anggota))

    def test_versi_eksplisit_dan_rollback(self):
        jumlah = KewajibanKamis.objects.count()
        with self.assertRaisesRegex(ValueError, "versi-baru"):
            buat_versi(FEB, 10)
        self.assertEqual(KewajibanKamis.objects.count(), jumlah)
        data, r = baca_versi(self.feb)
        del r.berlaku[FEB]
        with patch("penjadwalan.arsip.susun", return_value=r), self.assertRaisesRegex(ValueError, "Cakupan"):
            buat_versi(FEB, 10, versi_baru=True, histori_draf=self.jan.versi)
        r = baca_versi(self.feb)[1]
        with patch("penjadwalan.arsip.susun", return_value=r):
            with patch.object(KewajibanKamis.objects, "bulk_create", side_effect=RuntimeError("gagal simpan")):
                with self.assertRaisesRegex(RuntimeError, "gagal simpan"):
                    buat_versi(FEB, 10, versi_baru=True, histori_draf=self.jan.versi)
            self.assertEqual(VersiJadwal.objects.count(), 2)
            self.assertEqual(Shift.objects.count(), 59)
            self.assertEqual(KewajibanKamis.objects.count(), jumlah)
            v2 = buat_versi(FEB, 10, versi_baru=True, histori_draf=self.jan.versi)
        self.assertEqual(v2.versi, 2)
        self.assertEqual(baca_versi(self.feb)[1].dasar, baca_versi(v2)[1].dasar)


class BatasSolverTests(TestCase):
    @override_settings(MODE_SIMULASI=True)
    def test_command_dua_bulan_dan_ekspor_histori(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("buat_jadwal", "2027-01", "--dua-bulan", "--tanpa-histori", "--batas-detik", "18", stdout=StringIO())
        jan, feb = VersiJadwal.objects.order_by("periode")
        self.assertEqual(feb.sebelumnya, jan)
        self.assertEqual((jan.shift.count(), feb.shift.count()), (31, 28))
        with TemporaryDirectory() as folder:
            berkas = Path(folder) / "histori.json"
            call_command("periksa_jadwal", "2027-01", "--ekspor-histori", str(berkas), stdout=StringIO())
            kode = dict(Personel.objects.values_list("nip_nrp", "pk"))
            histori = Histori.baca(json.loads(berkas.read_text(encoding="utf-8")), JAN, kode)
            self.assertEqual(histori, histori_dari(jan))

    def test_kamis_dalam_bulan_cuti_diketahui_sebelum_sabtu(self):
        orang = {i: {"tingkat": i} for i in range(1, 19)}
        tersedia = {d: set(orang) for d in kalender(JAN)}
        sabtu, kamis = date(2027, 1, 9), date(2027, 1, 14)
        tersedia[sabtu], tersedia[kamis] = {7, 8}, {1, 7}
        data = Masukan(JAN, time(8), orang, tersedia, Histori())
        r = susun(data, 18)
        self.assertEqual(pelanggaran(data, r), [])
        self.assertEqual(r.dasar[sabtu], (8, 7))
        self.assertEqual(r.dasar[kamis], (8, 7))
        self.assertEqual(r.berlaku[kamis], (7, 1))  # Anggota dasar menjadi PA berlaku.

    def test_awal_eksplisit_mustahil_dan_waktu_habis(self):
        with self.assertRaisesRegex(ValueError, "Pilih"):
            buat_versi(JAN, 10)
        gol = Pangkat.objects.create(nama="Satu", kelompok="PNS", tingkat=1)
        Personel.objects.create(nip_nrp="01", nama="Satu", pangkat=gol)
        dua = Personel.objects.create(nip_nrp="02", nama="Dua", pangkat=gol)
        with self.assertRaisesRegex(TidakAdaSolusi, "dua tingkat"):
            buat_versi(JAN, 10, tanpa=True)
        dua.pangkat = Pangkat.objects.create(nama="Dua", kelompok="PNS", tingkat=2)
        dua.save()
        with self.assertRaisesRegex(TidakAdaSolusi, "CP-SAT"):
            buat_versi(JAN, 10, tanpa=True)
        with self.assertRaises(WaktuHabis):
            buat_versi(JAN, 1e-9, tanpa=True)
        self.assertFalse(VersiJadwal.objects.exists())
        self.assertFalse(Shift.objects.exists())
        self.assertFalse(KewajibanKamis.objects.exists())
