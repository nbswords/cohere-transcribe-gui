# Creates a Python 3.12 virtual environment with everything the GUI needs,
# including transformers from git main for Cohere Transcribe 2.0.
#
# Usage: .\setup_env.ps1 [-Torch cu128|cu126|cpu] [-VenvDir <path>]
#   -Torch   PyTorch build: cu128 for recent NVIDIA drivers (default),
#            cu126 for older drivers, cpu without an NVIDIA GPU.
#   -VenvDir where to create the environment (default: .venv next to this script)
param(
    [ValidateSet("cu128", "cu126", "cpu")]
    [string]$Torch = "cu128",
    [string]$VenvDir = (Join-Path $PSScriptRoot ".venv")
)
$ErrorActionPreference = "Stop"

# uv is a native program: a failed install sets $LASTEXITCODE instead of throwing.
function Invoke-Uv {
    uv @args
    if ($LASTEXITCODE -ne 0) { throw "uv $($args -join ' ') failed with exit code $LASTEXITCODE" }
}

# --clear: running setup again rebuilds the environment instead of stopping at the old one.
Invoke-Uv venv --clear --python 3.12 $VenvDir
# torchaudio must match the torch build, so both come from the PyTorch index first.
Invoke-Uv pip install --python $VenvDir "torch==2.7.1" "torchaudio==2.7.1" --index-url "https://download.pytorch.org/whl/$Torch"
Invoke-Uv pip install --python $VenvDir -r (Join-Path $PSScriptRoot "requirements.txt")
