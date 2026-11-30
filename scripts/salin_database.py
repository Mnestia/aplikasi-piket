"""Cadangkan atau pulihkan database piket ke berkas baru melalui SQLite Backup API."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def salin(sumber, tujuan):
    with closing(sqlite3.connect(sumber.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as asal:
        if not asal.execute("SELECT 1 FROM sqlite_master WHERE name='laporan_cetakanjadwal'").fetchone():
            raise ValueError("Sumber harus berupa database piket dengan tabel arsip PDF.")
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        tujuan.touch(exist_ok=False)
        try:
            with closing(sqlite3.connect(tujuan)) as salinan:
                asal.backup(salinan)
                if salinan.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Hasil pemeriksaan integritas salinan gagal.")
        except BaseException:
            tujuan.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sumber", type=Path)
    parser.add_argument("tujuan", type=Path, help="Berkas baru, termasuk nama dan ekstensi .sqlite3")
    opsi = parser.parse_args()
    try:
        salin(opsi.sumber, opsi.tujuan)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Penyalinan gagal: {exc}\n")
    print(f"Salinan database dan arsip PDF telah diperiksa: {opsi.tujuan}")
