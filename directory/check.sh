#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for stage in write read; do
  copy/with-font /usr/bin/python3 sneakernet/test_restart.py --directory qt "$stage"
done
for stage in write read; do
  python3 sneakernet/test_restart.py --directory chromium "$stage"
done
cmp directory/evidence/qt.txt directory/evidence/chromium.txt
