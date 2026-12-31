#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py compiler)
export RISC_RESULTS
qt() { copy/with-font "${QT_PYTHON:-/usr/bin/python3}" "$@"; }
qt examples/compiler/test_edges.py
for mode in write read; do
  qt examples/compiler/test_restart.py qt "$mode"
  python3 examples/compiler/test_restart.py chromium "$mode"
done
python3 examples/compiler/test_restart.py chromium demo
cmp examples/compiler/fixtures/Compiler.txt "$RISC_RESULTS/qt/Compiler.txt"
for sheet in Compiler Repeated; do
  cmp "$RISC_RESULTS/qt/$sheet.txt" "$RISC_RESULTS/chromium/$sheet.txt"
done
