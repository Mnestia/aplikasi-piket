@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "DJANGO_SETTINGS_MODULE=config.settings"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" goto instalasi
if not exist ".env" if not defined DJANGO_SECRET_KEY goto instalasi
if not exist "db.sqlite3" goto instalasi
"%PY%" manage.py check
if errorlevel 1 goto instalasi
"%PY%" manage.py migrate --check
if errorlevel 1 goto instalasi
"%PY%" manage.py shell -v 0 -c "from django.contrib.auth import get_user_model; import sys; sys.exit(0 if get_user_model().objects.filter(is_active=True, is_staff=True).exists() else 1)"
if errorlevel 1 goto akun
echo Buka http://127.0.0.1:8000/dashboard/ pada browser. Tekan Ctrl+C untuk berhenti.
"%PY%" manage.py runserver 127.0.0.1:8000 --noreload
if errorlevel 1 goto gagal
exit /b 0

:instalasi
echo Buka PowerShell di folder proyek. Ikuti bagian Instalasi pertama di README.md.
echo Untuk instalasi baru, pasang Python 3.14 64-bit, lalu jalankan:
echo   py -3.14 -m venv .venv
echo   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
echo   .\.venv\Scripts\python.exe .\scripts\siapkan_env.py
echo   .\.venv\Scripts\python.exe manage.py migrate
echo Untuk memperbarui instalasi lama, pasang requirements lalu jalankan migrate.
:akun
echo Jika akun admin lokal belum tersedia, buat sekali dari PowerShell:
echo   .\.venv\Scripts\python.exe manage.py createsuperuser
:gagal
pause
exit /b 1
