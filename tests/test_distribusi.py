import os
import shutil
import sqlite3
import subprocess
import sys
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
                self.assertIn("aplikasi-piket/scripts/pilih_python.ps1", arsip.namelist())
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


@skipUnless(sys.platform == "win32", "Pemilihan interpreter menggunakan Windows PowerShell.")
class PeluncurWindowsTests(TestCase):
    def test_kandidat_harus_memasang_requirements_dan_memulihkan_venv_lama(self):
        with TemporaryDirectory(prefix="Piket uji ") as folder:
            root = Path(folder)
            skrip = root / "scripts" / "pilih_python.ps1"
            skrip.parent.mkdir()
            shutil.copyfile(PROYEK / "scripts" / skrip.name, skrip)
            powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            cmd = [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", skrip]
            env = {**os.environ, "PATH": str(root)}
            gagal = subprocess.run(cmd, env=env, capture_output=True)
            self.assertNotEqual(gagal.returncode, 0)
            self.assertIn(b"Python 3.x tidak ditemukan", gagal.stdout)
            self.assertFalse((root / ".venv").exists())

            # Percobaan offline yang pasti gagal, termasuk jika Python global memiliki Django.
            (root / "requirements.txt").write_text("piket-paket-tidak-ada==1.0\n")
            lama = root / ".venv"
            lama.mkdir()
            penanda = lama / "penanda"
            penanda.write_bytes(b"lingkungan milik operator")
            env["PIP_NO_INDEX"] = "1"
            env["PATH"] = str(Path(sys._base_executable).parent)
            hasil = subprocess.run(cmd, env=env, capture_output=True)
            self.assertNotEqual(hasil.returncode, 0)
            self.assertIn(b"Pemasangan requirements gagal", hasil.stdout)
            self.assertIn(b"piket-paket-tidak-ada", hasil.stdout)
            self.assertEqual(penanda.read_bytes(), b"lingkungan milik operator")
            self.assertFalse((lama / "pyvenv.cfg").exists())
            self.assertFalse((root / "db.sqlite3").exists())

            # pip berhasil dengan berkas kosong, tetapi Django di luar kandidat
            # tidak boleh membuat pemeriksaan impor di dalam .venv berhasil.
            (root / "requirements.txt").write_text("")
            hasil = subprocess.run(cmd, env=env, capture_output=True)
            self.assertNotEqual(hasil.returncode, 0)
            self.assertIn(b"Impor dependensi utama gagal", hasil.stdout)
            self.assertIn(b"No module named 'django'", hasil.stdout)
            self.assertEqual(penanda.read_bytes(), b"lingkungan milik operator")
            self.assertFalse(list(root.glob(".venv-sebelumnya-*")))
