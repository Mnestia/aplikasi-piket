import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock, skipUnless
from zipfile import ZipFile

from personel.management.commands.seed_demo import NAMA_DEMO
from scripts.buat_paket import PROYEK, buat_paket


@skipUnless((PROYEK / ".git").exists(), "Uji pembuatan ZIP dijalankan dari clone Git.")
class DistribusiWindowsTests(TestCase):
    def test_zip_berisi_source_dan_database_awal_dari_seeder(self):
        with TemporaryDirectory() as folder:
            tujuan = Path(folder)
            with mock.patch.dict(os.environ, DJANGO_SETTINGS_MODULE="config.simulasi"):
                paket = buat_paket(tujuan)
            with ZipFile(paket) as arsip:
                self.assertIsNone(arsip.testzip())
                for nama in arsip.namelist():
                    path = Path(nama)
                    self.assertEqual(path.parts[0], "aplikasi-piket")
                    self.assertFalse(set(path.parts) & {
                        ".git", ".venv", ".env", "dist", "exports", "media", "backups", "__pycache__",
                    })
                    if path.suffix in {".sqlite3", ".sqlite", ".db"}:
                        self.assertEqual(nama, "aplikasi-piket/db.sqlite3")
                self.assertEqual(arsip.read("aplikasi-piket/README.md"), (PROYEK / "README.md").read_bytes())
                db_path = arsip.extract("aplikasi-piket/db.sqlite3", tujuan)
            with closing(sqlite3.connect(db_path)) as db:
                personel = dict(db.execute("SELECT nip_nrp, nama FROM personel_personel"))
                self.assertEqual(personel, {f"000SIM{i:03}": nama for i, nama in NAMA_DEMO.items()})
                for tabel, jumlah in {
                    "personel_pangkat": 6, "personel_ketidakhadiran": 5, "auth_user": 0,
                    "django_session": 0, "penjadwalan_versijadwal": 0, "penjadwalan_shift": 0,
                    "penjadwalan_pengesahan": 0, "laporan_cetakanjadwal": 0,
                }.items():
                    with self.subTest(tabel=tabel):
                        self.assertEqual(db.execute(f"SELECT COUNT(*) FROM {tabel}").fetchone(), (jumlah,))
