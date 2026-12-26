#!/bin/sh
# Set up and smoke-test the shipped font, with no root access or font install.
set -eu
cd "$(dirname "$0")"
if [ "$(uname -s)" != Linux ]; then
    printf '%s\n' 'This launcher is for Linux. See README.md for other platforms.' >&2
    exit 1
fi
if [ "${1:-}" = "--system-python" ]; then
    PY=${PYTHON:-python3}
elif [ "$#" -eq 0 ]; then
    python3 -m venv .venv
    PY=.venv/bin/python
    "$PY" -m pip --disable-pip-version-check install -r requirements.txt
else
    printf '%s\n' 'Usage: sh setup-linux.sh [--system-python]' >&2
    exit 2
fi
sha256sum -c SHA256SUMS.shipped-font
"$PY" smoke-linux.py
printf '\nLaunch the interactive shell from this directory:\n  %s terminal.py\n' "$PY"
