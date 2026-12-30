#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for stage in write read; do
  copy/with-font /usr/bin/python3 sneakernet/test_restart.py --files qt "$stage"
done
for stage in write read; do
  python3 sneakernet/test_restart.py --files chromium "$stage"
done
cmp aout/evidence/qt.txt aout/evidence/chromium.txt
