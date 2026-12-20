# Builds the Windows release: CohereTranscribeGUI.exe in one folder, packed into .zip files small
# enough for GitHub releases (under 2 GiB each).
#
# Usage: .\packaging\build_exe.ps1 -Version 1.0.0 [-Torch cu128|cu126|cpu]
# Needs uv.
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [ValidateSet("cu128", "cu126", "cpu")][string]$Torch = "cu128"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$BuildVenv = Join-Path $Root ".venv-build"
# Each version keeps its own folder, so an earlier build stays available to compare or reupload.
$Dist = Join-Path $Root "dist\v$Version"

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

$ArchiveStem = Join-Path $Dist "CohereTranscribeGUI-v$Version"
Remove-Item "$ArchiveStem*.zip" -ErrorAction SilentlyContinue
Invoke-Native (Join-Path $BuildVenv "Scripts\python.exe") @((Join-Path $PSScriptRoot "pack_release.py"), $AppDir, $ArchiveStem)
