# Adds or removes "Mizansen ile Tasnif Et" on Windows Explorer folder right-click menu (current user, no admin).
param([switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$keyPath = 'HKCU:\Software\Classes\Directory\shell\MizansenQuickSort'
$cmdPath = "$keyPath\command"

if ($Uninstall) {
    if (Test-Path $keyPath) {
        Remove-Item -Path $keyPath -Recurse -Force
        Write-Host 'Sag tik menusu kaldirildi.'
    } else {
        Write-Host 'Kayit zaten bulunamadi.'
    }
    exit 0
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$mainPy = Join-Path $repoRoot 'main.py'
$python = (Get-Command pythonw -ErrorAction SilentlyContinue).Source
if (-not $python) { $python = (Get-Command python -ErrorAction SilentlyContinue).Source }
if (-not $python) { throw 'Python bulunamadi.' }

New-Item -Path $cmdPath -Force | Out-Null
Set-Item -Path $keyPath -Value 'Mizansen ile Tasnif Et'
Set-Item -Path $cmdPath -Value "`"$python`" `"$mainPy`" --quick-sort `"%1`""
Write-Host 'Sag tik menusu eklendi: Mizansen ile Tasnif Et'
