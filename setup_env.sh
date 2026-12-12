#!/usr/bin/env bash
# Creates a Python 3.12 virtual environment with everything the GUI needs,
# including transformers from git main for Cohere Transcribe 2.0. The Linux twin of setup_env.ps1.
#
# Usage: ./setup_env.sh [--torch cu128|cu126|cpu] [--venv-dir <path>]
#   --torch    PyTorch build: cu128 for recent NVIDIA drivers (default),
#              cu126 for older drivers, cpu without an NVIDIA GPU.
#   --venv-dir where to create the environment (default: .venv next to this script)
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
torch_build="cu128"
venv_dir="$script_dir/.venv"

while [ $# -gt 0 ]; do
    case "$1" in
        --torch) torch_build="$2"; shift 2 ;;
        --venv-dir) venv_dir="$2"; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done
case "$torch_build" in
    cu128|cu126|cpu) ;;
    *) echo "--torch must be cu128, cu126 or cpu" >&2; exit 2 ;;
esac
if ! command -v uv >/dev/null; then
    echo "uv is needed: see https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 1
fi

# --clear: running setup again rebuilds the environment instead of stopping at the old one.
uv venv --clear --python 3.12 "$venv_dir"
# torchaudio must match the torch build, so both come from the PyTorch index first.
uv pip install --python "$venv_dir" "torch==2.7.1" "torchaudio==2.7.1" \
    --index-url "https://download.pytorch.org/whl/$torch_build"
uv pip install --python "$venv_dir" -r "$script_dir/requirements.txt"
