"""Bangun distribusi Windows dari source proyek dan database fiktif yang baru."""

import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


PROYEK = Path(__file__).resolve().parents[1]
BERKAS = (
    "manage.py", "requirements.txt", "README.md", "AGENTS.md", ".env.example", "jalankan.bat",
    "docs/aturan-piket.md", "docs/penggantian.md", "scripts/salin_database.py",
    "scripts/siapkan_env.py", "scripts/mulai.py", "scripts/pilih_python.ps1", "scripts/buat_paket.py",
)
# Hanya source yang dilacak Git dari direktori aplikasi yang boleh ikut.
POLA = (
    "config/*.py", "laporan/*.py", "penjadwalan/*.py", "personel/*.py", "tests/*.py",
    "templates/*.html", "static/css/*.css", "static/js/*.js",
)


def periksa_database(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        identitas = db.execute("SELECT nip_nrp FROM personel_personel ORDER BY nip_nrp")
        if [row[0] for row in identitas] != [f"000SIM{i:03}" for i in range(1, 37)]:
            raise ValueError("Identitas personel di database distribusi tidak sesuai.")
        for tabel in ("auth_user", "django_session", "penjadwalan_versijadwal",
                      "penjadwalan_pengesahan", "laporan_cetakanjadwal"):
            if db.execute(f"SELECT 1 FROM {tabel} LIMIT 1").fetchone():
                raise ValueError(f"Tabel {tabel} harus kosong sebelum dibagikan.")
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("Pemeriksaan integritas SQLite gagal.")


def buat_paket(tujuan):
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", *POLA], cwd=PROYEK)
    berkas = sorted(set(BERKAS).union(os.fsdecode(p) for p in tracked.split(b"\0") if p))
    tujuan.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=tujuan) as sementara:
        salinan = Path(sementara) / "aplikasi-piket"
        for nama in berkas:
            sumber = PROYEK / nama
            if sumber.resolve(strict=True) != sumber:
                raise ValueError(f"Tautan berkas tidak dapat dikemas: {nama}")
            target = salinan / nama
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sumber, target)

        # BASE_DIR Django sekarang menunjuk ke salinan tanpa .env atau database.
        env = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings",
               "DJANGO_SECRET_KEY": secrets.token_urlsafe(48)}
        for perintah in (["migrate", "--noinput"], ["seed_demo"]):
            subprocess.run([sys.executable, "-E", "-B", "manage.py", *perintah],
                           cwd=salinan, env=env, check=True)
        periksa_database(salinan / "db.sqlite3")

        # Di Windows, ZIP mewarisi izin folder distribusi ketika berkas dibuat.
        hasil = tujuan / "aplikasi-piket.zip"
        with NamedTemporaryFile(dir=tujuan, suffix=".zip.tmp", delete_on_close=False) as zip_baru:
            with ZipFile(zip_baru, "w", ZIP_DEFLATED) as arsip:
                for nama in [*berkas, "db.sqlite3"]:
                    arsip.write(salinan / nama, f"aplikasi-piket/{nama}")
            zip_baru.close()
            Path(zip_baru.name).replace(hasil)
    return hasil


if __name__ == "__main__":
    print(f"Paket siap dibagikan: {buat_paket(PROYEK / 'dist')}")
