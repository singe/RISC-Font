#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for stage in write read; do
  copy/with-font /usr/bin/python3 sneakernet/test_restart.py qt "$stage"
done
for stage in write read; do
  python3 sneakernet/test_restart.py chromium "$stage"
done
cmp sneakernet/evidence/qt.txt sneakernet/evidence/chromium.txt
