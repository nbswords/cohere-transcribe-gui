#!/usr/bin/env bash
# Starts the GUI with the environment built by setup_env.sh.
# Usage: ./run_gui.sh [--venv-dir <path>]
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
venv_dir="$script_dir/.venv"
if [ "${1:-}" = "--venv-dir" ]; then
    venv_dir="$2"
fi

cd "$script_dir"
exec "$venv_dir/bin/python" CohereTranscribeGUI.py
