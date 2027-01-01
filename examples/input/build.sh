#!/bin/sh
# Rebuild the guest independently of the editor and the release font.
set -eu
cd "$(dirname "$0")/../.."
dir=${1:-results/input-build}
mkdir -p "$dir"
python3 tools/rfxpack.py --source examples/input/ask.c --output "$dir/ask.rfx"
python3 examples/executables/encode.py "$dir/ask.rfx" >"$dir/ask.txt"
printf 'ask installer %s\n' "$(cat "$dir/ask.txt")"
