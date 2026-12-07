# Seluruh percobaan memakai path akhir .venv karena skrip pip menyimpan path absolut.
$ErrorActionPreference = 'Stop'
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
$proyek = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $proyek '.venv'
$pythonVenv = Join-Path $venv 'Scripts\python.exe'
$petunjuk = 'Jika perlu memasang Python, pilih penginstal Windows x64 di python.org dan aktifkan py atau PATH. Pernah lulus uji: 3.12.13, 3.13.13, 3.14.4, 3.14.7.'

function Get-Kandidat {
    $paths = @(Get-Command python*.exe,pypy*.exe -CommandType Application -All -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^(python|pypy)(3(\.\d+)*t?)?\.exe$' } |
        ForEach-Object { $_.Source })
    $launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
    if ($launcher) {
        try {
            $paths += @(& $launcher.Source -0p 2>$null | ForEach-Object {
                if ($_ -match '^\s*-\S+\s+(?:\*\s*)?(.+?\.exe)\s*$') { $Matches[1] }
            })
        } catch { Write-Verbose 'Daftar py.exe tidak tersedia. Memeriksa PATH.' }
    }
    foreach ($path in ($paths | Select-Object -Unique)) {
        if ($path -eq $pythonVenv -or -not (Test-Path -LiteralPath $path -PathType Leaf)) { continue }
        try {
            $nomor = & $path -E -s -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $nomor -match '^3\.\d+\.\d+$') {
                [pscustomobject]@{ Python = $path; Versi = [version]$nomor }
            }
        } catch { Write-Verbose "Interpreter tidak dapat dijalankan: $path" }
    }
}

function Invoke-Langkah($python, $tahap, [string[]]$argumen) {
    # PowerShell 5 merepresentasikan stderr sebagai ErrorRecord, termasuk keluaran pip.
    $ErrorActionPreference = 'Continue'
    try {
        $keluaran = & $python @argumen 2>&1
        if ($? -and $LASTEXITCODE -eq 0) { return $true }
    } catch {
        Write-Host "  $tahap gagal. $($_.Exception.Message)"
        return $false
    }
    $pesan = @($keluaran | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
    $sebab = $pesan | Where-Object { $_ -match 'ERROR:|Error:|Exception:|\([\w.]+\.[EW]\d+\)' } | Select-Object -Last 1
    if (-not $sebab) { $sebab = $pesan | Select-Object -Last 1 }
    Write-Host "  $tahap gagal ($LASTEXITCODE). $sebab"
    return $false
}

function Test-Lingkungan {
    if (-not (Test-Path -LiteralPath $pythonVenv -PathType Leaf)) {
        Write-Host '  Python .venv tidak ditemukan.'
        return $false
    }
    $cekVenv = "import os,sys; sys.exit(0 if sys.version_info[0]==3 and sys.prefix!=sys.base_prefix and os.path.samefile(sys.prefix,sys.argv[1]) else 'Bukan virtual environment proyek.')"
    if (-not (Invoke-Langkah $pythonVenv 'Pemeriksaan .venv' @('-E','-s','-c',$cekVenv,$venv))) { return $false }
    $cfg = Join-Path $venv 'pyvenv.cfg'
    if (Select-String -LiteralPath $cfg -Pattern '^\s*include-system-site-packages\s*=\s*true\s*$' -Quiet) {
        Write-Host '  .venv memakai paket global. Mencoba lingkungan terisolasi.'
        return $false
    }
    Write-Host '  Memeriksa pemasangan requirements.txt di .venv...'
    $pip = @('-E','-s','-m','pip','--require-virtualenv','--disable-pip-version-check','--no-input')
    if (-not (Invoke-Langkah $pythonVenv 'Pemasangan requirements' ($pip + @('install','-q','--prefix',$venv,'-r',(Join-Path $proyek 'requirements.txt'))))) { return $false }
    if (-not (Invoke-Langkah $pythonVenv 'pip check' ($pip + 'check'))) { return $false }
    $impor = 'import django, dotenv, markdown, numpy, pandas; from ortools.sat.python import cp_model; from reportlab.pdfgen import canvas; from PIL import Image'
    if (-not (Invoke-Langkah $pythonVenv 'Impor dependensi utama' @('-I','-c',$impor))) { return $false }
    return (Invoke-Langkah $pythonVenv 'manage.py check' @('-E','-s',(Join-Path $proyek 'manage.py'),'check','--settings=config.settings'))
}

try {
    $kunci = [IO.FileStream]::new((Join-Path $proyek '.piket-setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None', 1, 'DeleteOnClose')
} catch {
    Write-Host "Folder proyek terkunci atau tidak dapat ditulis. $($_.Exception.Message)"
    exit 1
}
$cadangan = $null
$lolos = $false
try {
    # Hanya untuk manage.py check sebelum konfigurasi instalasi pertama dibuat.
    if (-not $env:DJANGO_SECRET_KEY -and -not (Test-Path -LiteralPath (Join-Path $proyek '.env'))) {
        $env:DJANGO_SECRET_KEY = [guid]::NewGuid().ToString('N')
    }
    if (Test-Path -LiteralPath $venv) {
        Write-Host 'Memeriksa .venv yang sudah ada...'
        if (Test-Lingkungan) {
            Write-Host "Menggunakan $(& $pythonVenv --version) dari .venv. Seluruh pemeriksaan lulus."
            exit 0
        }
    }
    $kandidat = @(Get-Kandidat | Sort-Object Versi -Descending)
    if (-not $kandidat) {
        Write-Host 'Python 3.x tidak ditemukan melalui py.exe atau PATH.'
        Write-Host $petunjuk
        exit 1
    }
    if (Test-Path -LiteralPath $venv) {
        $cadangan = ".venv-sebelumnya-$([guid]::NewGuid().ToString('N'))"
        Rename-Item -LiteralPath $venv -NewName $cadangan
    }
    foreach ($item in $kandidat) {
        Write-Host "Mencoba Python $($item.Versi) dari $($item.Python)..."
        $dibuat = New-Item -ItemType Directory -Path $venv
        try {
            if ((Invoke-Langkah $item.Python 'Pembuatan .venv' @('-E','-s','-m','venv',$venv)) -and (Test-Lingkungan)) {
                $lolos = $true
                Write-Host "Menggunakan Python $($item.Versi) dari .venv. Seluruh pemeriksaan lulus."
                if ($cadangan) { Write-Host "Lingkungan sebelumnya tersimpan di $cadangan." }
                exit 0
            }
        } finally {
            if (-not $lolos -and $dibuat.FullName -eq (Join-Path $proyek '.venv') -and $dibuat.Parent.FullName -eq $proyek) {
                Remove-Item -LiteralPath $dibuat.FullName -Recurse -Force
            }
        }
    }
    Write-Host 'Seluruh kandidat gagal. Periksa penyebab di atas serta panduan Python dalam README.md.'
    Write-Host $petunjuk
    exit 1
} finally {
    try {
        if ($cadangan -and -not $lolos -and -not (Test-Path -LiteralPath $venv)) {
            Rename-Item -LiteralPath (Join-Path $proyek $cadangan) -NewName '.venv'
        }
    } finally { $kunci.Dispose() }
}
