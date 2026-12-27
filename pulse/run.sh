#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 build.py --unguarded --out "$tmp"
cp with-font "$tmp/"
"$tmp/with-font" /usr/bin/python3 test.py control
for mode in mixed repeat wrap alternate reuse; do
    ./with-font /usr/bin/python3 test.py "$mode"
done
./with-font /usr/bin/python3 narrow.py
python3 replay.py
