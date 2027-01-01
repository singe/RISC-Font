#!/bin/sh
# Run the original probe without using its hard-coded scratch destination.
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export PYTHONPATH="$PWD:$PWD/experiments/editor${PYTHONPATH:+:$PYTHONPATH}"
cp experiments/editor/with-font "$tmp/"
sed "s|/tmp/tw/|$tmp/|" experiments/point-cache/build.py >"$tmp/build.py"
python3 "$tmp/build.py"
"$tmp/with-font" /usr/bin/python3 experiments/point-cache/qt.py AB CB CD AE
"$tmp/with-font" /usr/bin/python3 experiments/point-cache/qt.py CB AB AD CE
