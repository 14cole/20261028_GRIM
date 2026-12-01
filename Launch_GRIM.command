#!/bin/bash
# Set up the project environment and open GRIM from Terminal or Finder.
set -euo pipefail
cd "$(dirname "$0")"

case "$#:${1:-}" in
    0:|1:--check) ;;
    1:--help) echo "Usage: ./Launch_GRIM.command [--check]"; exit 0 ;;
    *) echo "Usage: ./Launch_GRIM.command [--check]" >&2; exit 2 ;;
esac

if [[ "$(uname -s)" != Darwin ]]; then
    echo "This launcher is for macOS." >&2
    exit 1
fi
version="$(sw_vers -productVersion)"
if (( ${version%%.*} < 14 )); then
    echo "The packaged Qt GUI requires macOS 14 (Sonoma) or later. This Mac runs $version." >&2
    exit 1
fi

supported_python() {
    "$1" -c 'import platform, sys, sysconfig
sys.exit(0 if sys.implementation.name == "cpython"
            and (3, 11) <= sys.version_info[:2] <= (3, 14)
            and platform.machine() in ("arm64", "x86_64")
            and not sysconfig.get_config_var("Py_GIL_DISABLED") else 1)' 2>/dev/null
}

venv_python=".venv/bin/python"
fresh=0
if [[ -e .venv ]]; then
    if [[ ! -x "$venv_python" ]] || ! supported_python "$venv_python"; then
        echo "The existing .venv needs a macOS CPython 3.11–3.14 environment. Rename it and run this launcher again." >&2
        exit 1
    fi
else
    candidates=(python3.12 python3.13 python3.14 python3.11 python3)
    candidates+=(/opt/homebrew/bin/python3.12 /usr/local/bin/python3.12
                 /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12)
    if [[ -n "${GRIM_PYTHON:-}" ]]; then candidates=("$GRIM_PYTHON"); fi
    for candidate in "${candidates[@]}"; do
        if command -v "$candidate" >/dev/null 2>&1 && supported_python "$candidate"; then
            "$candidate" -m venv .venv
            fresh=1
            break
        fi
    done
    if [[ ! -x "$venv_python" ]]; then
        echo "Install 64-bit Python 3.12 from python.org or run 'brew install python@3.12', then open this launcher again." >&2
        exit 1
    fi
fi

"$venv_python" -m pip install --quiet --disable-pip-version-check --only-binary=:all: -r requirements.txt
if [[ "${1:-}" == --check ]]; then
    exec "$venv_python" tools/GHOST/verify_macos_native.py --gui-smoke
elif (( fresh )); then
    "$venv_python" tools/GHOST/verify_macos_native.py
else
    "$venv_python" tools/GHOST/verify_macos_native.py --load-only
fi
exec "$venv_python" GRIM_Backend/run_gui.py
