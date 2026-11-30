"""Buat konfigurasi privat untuk instalasi baru."""

import secrets
from pathlib import Path


def main():
    tujuan = Path(__file__).resolve().parents[1] / ".env"
    try:
        with tujuan.open("x", encoding="utf-8") as berkas:
            berkas.write(f"DJANGO_SECRET_KEY={secrets.token_urlsafe(48)}\n")
    except FileExistsError:
        print(".env sudah ada. Konfigurasi lama tetap tersimpan.")
    else:
        print(".env siap digunakan.")


if __name__ == "__main__":
    main()
