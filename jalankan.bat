@echo off
setlocal
cd /d "%~dp0" || goto gagal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\pilih_python.ps1"
if errorlevel 1 goto gagal
".venv\Scripts\python.exe" -E -s scripts\mulai.py
if errorlevel 1 goto gagal
exit /b 0

:gagal
echo Periksa pesan di atas dan bagian Mulai cepat di Windows pada README.md.
pause
exit /b 1
