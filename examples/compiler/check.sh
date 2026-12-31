#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
qt() { copy/with-font "${QT_PYTHON:-/usr/bin/python3}" "$@"; }
qt examples/compiler/test_edges.py
for mode in write read; do
  qt examples/compiler/test_restart.py qt "$mode"
  python3 examples/compiler/test_restart.py chromium "$mode"
done
python3 examples/compiler/test_restart.py chromium demo
for sheet in Compiler Repeated; do
  cmp "examples/compiler/evidence/qt/$sheet.txt" "examples/compiler/evidence/chromium/$sheet.txt"
done
