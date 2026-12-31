# Builds dist\NotCensorship-Setup-<version>.exe.
# Needs Python 3.11+, Node.js 24 and Inno Setup 6 (set $env:ISCC if it is somewhere unusual).
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}

$iscc = @(
    $env:ISCC
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 is not installed: https://jrsoftware.org/isdl.php' }

if (-not (Test-Path frontend\node_modules)) { Invoke-Checked npm @('--prefix', 'frontend', 'ci') }
Invoke-Checked npm @('--prefix', 'frontend', 'run', 'build')

# A fresh environment, so only the app's own dependencies end up in the installer.
Invoke-Checked python @('-m', 'venv', '--clear', 'build\venv')
$python = 'build\venv\Scripts\python.exe'
Invoke-Checked $python @('-m', 'pip', 'install', '--quiet', '.[desktop,build]')
$version = & $python -c 'import notcensorship; print(notcensorship.__version__)'

Invoke-Checked $python @(
    '-m', 'PyInstaller', '--noconfirm', '--clean', '--log-level', 'WARN',
    '--distpath', 'build\pyinstaller', '--workpath', 'build\work', 'installer\notcensorship.spec'
)
Invoke-Checked $iscc @('/Qp', "/DAppVersion=$version", 'installer\installer.iss')
Write-Host "Built dist\NotCensorship-Setup-$version.exe"
