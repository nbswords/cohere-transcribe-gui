# Builds the Windows release: CohereTranscribeGUI.exe in one folder, packed into 7-Zip parts small
# enough for GitHub releases (2 GB per file).
#
# Usage: .\packaging\build_exe.ps1 -Version 1.0.0 [-Torch cu128|cu126|cpu]
# Needs uv and 7-Zip (7z.exe on PATH or in its default folder).
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [ValidateSet("cu128", "cu126", "cpu")][string]$Torch = "cu128"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$BuildVenv = Join-Path $Root ".venv-build"
$Dist = Join-Path $Root "dist"

function Invoke-Native {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program $($Arguments -join ' ') failed with exit code $LASTEXITCODE" }
}

# A separate, fresh environment, so the build holds only what the app needs.
if (Test-Path $BuildVenv) { Remove-Item $BuildVenv -Recurse -Force }
& (Join-Path $Root "setup_env.ps1") -Torch $Torch -VenvDir $BuildVenv
Invoke-Native uv @("pip", "install", "--python", $BuildVenv, "pyinstaller==6.22.3")

Invoke-Native (Join-Path $BuildVenv "Scripts\pyinstaller.exe") @(
    "--noconfirm", "--clean", "--distpath", $Dist, "--workpath", (Join-Path $Root "build"),
    (Join-Path $PSScriptRoot "CohereTranscribeGUI.spec")
)
$AppDir = Join-Path $Dist "CohereTranscribeGUI"
# Static link libraries are only for compiling against torch; the app never loads them.
Get-ChildItem $AppDir -Recurse -Filter *.lib | Remove-Item
Copy-Item (Join-Path $Root "LICENSE") $AppDir
Copy-Item (Join-Path $PSScriptRoot "README-release.txt") (Join-Path $AppDir "README.txt")

$SevenZip = (Get-Command 7z.exe -ErrorAction SilentlyContinue).Source
if (-not $SevenZip) { $SevenZip = "C:\Program Files\7-Zip\7z.exe" }
$Archive = Join-Path $Dist "CohereTranscribeGUI-$Version-windows-x64-$Torch.7z"
Remove-Item "$Archive*" -ErrorAction SilentlyContinue
Invoke-Native $SevenZip @("a", "-t7z", "-mx=7", "-v1900m", $Archive, $AppDir)
Get-ChildItem "$Archive*" | ForEach-Object { "{0}  {1:N0} MB" -f $_.Name, ($_.Length / 1MB) }
