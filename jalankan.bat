@echo off
setlocal
cd /d "%~dp0" || goto gagal
set "PY=.venv\Scripts\python.exe"
set "CEK=import sys, struct; sys.exit(0 if sys.version_info[:2] == (3, 14) and struct.calcsize('P') == 8 else 1)"
if exist "%PY%" goto mulai
for %%P in ("py -3.14" "python3.14" "python") do (
    %%~P -c "%CEK%" >nul 2>&1
    if not errorlevel 1 (
        echo Menyiapkan .venv di folder aplikasi...
        %%~P -m venv ".venv"
        if errorlevel 1 goto gagal
        goto mulai
    )
)
goto python

:mulai
"%PY%" -c "%CEK%" >nul 2>&1
if errorlevel 1 goto python
"%PY%" scripts\mulai.py
if errorlevel 1 goto gagal
exit /b 0

:python
echo Aplikasi memerlukan Python 3.14 untuk Windows 64-bit.
echo Pasang Windows installer ^(64-bit^) dari python.org sesuai README.md.
echo Aktifkan Python Launcher atau pilihan Add python.exe to PATH saat instalasi.
echo Jika .venv lama tidak cocok, ganti namanya lalu buka kembali jalankan.bat.
:gagal
echo Periksa pesan di atas dan bagian Mulai cepat di Windows pada README.md.
pause
exit /b 1
