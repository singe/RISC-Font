#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
qt() { copy/with-font "${QT_PYTHON:-/usr/bin/python3}" "$@"; }
qt kindling/test_edges.py
for mode in write read; do
  qt kindling/test_restart.py qt "$mode"
  python3 kindling/test_restart.py chromium "$mode"
done
python3 kindling/test_restart.py chromium demo
for sheet in Compiler Repeated; do
  cmp "kindling/evidence/qt/$sheet.txt" "kindling/evidence/chromium/$sheet.txt"
done
