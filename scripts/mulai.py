"""Siapkan dan jalankan aplikasi kerja dari virtual environment Windows."""

import os
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from siapkan_env import main as siapkan_env


PROYEK = Path(__file__).resolve().parents[1]


def dependensi_siap():
    for baris in (PROYEK / "requirements.txt").read_text(encoding="utf-8").splitlines():
        nama, pin = baris.split("==")
        try:
            if version(nama) != pin:
                return False
        except PackageNotFoundError:
            return False
    return True


def main():
    os.chdir(PROYEK)
    if not (PROYEK / "db.sqlite3").is_file():
        sys.exit("db.sqlite3 belum ada. Ekstrak ZIP secara lengkap ke folder baru. "
                 "Untuk clone GitHub, ikuti instalasi manual di README.md.")
    port = os.environ.get("PIKET_PORT", "8000")
    if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
        sys.exit("PIKET_PORT harus berupa nomor port antara 1 dan 65535.")
    if not dependensi_siap():
        print("Memasang dependensi. Siapkan koneksi internet untuk pemasangan ini.", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
    if not (PROYEK / ".env").exists():
        siapkan_env()

    sys.path.insert(0, str(PROYEK))
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    import django
    from django.contrib.auth import get_user_model
    from django.core.management import call_command

    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    admin = get_user_model().objects.filter(is_active=True, is_staff=True, is_superuser=True)
    if not admin.exists():
        print("Buat akun admin pribadi. Kata sandi tidak ditampilkan saat diketik.", flush=True)
        call_command("createsuperuser")
        if not admin.exists():
            sys.exit("Akun admin belum dibuat. Buka kembali jalankan.bat untuk melanjutkan.")
    alamat = f"127.0.0.1:{port}"
    print(f"Buka http://{alamat}/ di browser. Tekan Ctrl+C untuk berhenti.", flush=True)
    call_command("runserver", alamat, use_reloader=False)


if __name__ == "__main__":
    main()
