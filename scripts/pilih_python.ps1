# Dipanggil oleh jalankan.bat, juga dapat dipakai untuk instalasi manual dari clone.
$ErrorActionPreference = 'Stop'
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
$proyek = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $proyek '.venv'
$pythonVenv = Join-Path $venv 'Scripts\python.exe'
$petunjuk = 'Pasang CPython Windows installer (64-bit / x64) dari python.org. Rentang wheel: 3.12 sampai 3.14. Diuji pada Windows: 3.12.13, 3.13.13, 3.14.4 dan 3.14.7.'

function Get-VersiKompatibel([string]$python) {
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { return }
    # OR-Tools menyediakan wheel CPython win_amd64 dengan GIL standar.
    $cek = @'
import sys, sysconfig
if not ((3, 12) <= sys.version_info[:2] <= (3, 14)
        and sys.implementation.name == 'cpython'
        and sysconfig.get_platform() == 'win-amd64'
        and not sysconfig.get_config_var('Py_GIL_DISABLED')):
    sys.exit(1)
print('%d.%d.%d' % sys.version_info[:3])
'@
    try {
        $versi = & $python -I -c $cek 2>$null
        if ($LASTEXITCODE -eq 0) { return [version]$versi }
    } catch {
        # Abaikan alias PATH atau entri launcher yang tidak bisa dijalankan.
        return
    }
}

if (Test-Path -LiteralPath $venv) {
    $versi = Get-VersiKompatibel $pythonVenv
    if (-not $versi) {
        Write-Host '.venv yang ada tidak dapat dipakai. Ganti nama folder .venv lalu jalankan kembali.'
        Write-Host $petunjuk
        exit 1
    }
    Write-Host "Menggunakan CPython $versi (Windows x64) dari .venv."
    exit 0
}

$nama = 'python.exe', 'python3.exe', 'python3.12.exe', 'python3.13.exe', 'python3.14.exe'
$kandidat = @(Get-Command $nama -CommandType Application -All -ErrorAction SilentlyContinue |
    ForEach-Object { $_.Source })
$launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
if ($launcher) {
    try {
        $kandidat += @(& $launcher.Source -0p 2>$null | ForEach-Object {
            if ($_ -match '^\s*-\S+\s+(?:\*\s*)?(.+?\.exe)\s*$') { $Matches[1] }
        })
    } catch { Write-Verbose 'Daftar py.exe tidak tersedia. Memeriksa PATH.' }
}

$tertinggi = $null
foreach ($python in ($kandidat | Select-Object -Unique)) {
    $versi = Get-VersiKompatibel $python
    if ($versi -and ($null -eq $tertinggi -or $versi -gt $tertinggi)) {
        $tertinggi = $versi
        $pilihan = $python
    }
}
if (-not $tertinggi) {
    Write-Host 'Interpreter yang kompatibel tidak ditemukan melalui Python Launcher atau PATH.'
    Write-Host $petunjuk
    exit 1
}
Write-Host "Menyiapkan .venv dengan CPython $tertinggi (Windows x64) dari $pilihan"
& $pilihan -I -m venv $venv
exit $LASTEXITCODE
