#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py file-api)
export RISC_RESULTS
for program in relay probe stamp; do
  for stage in write read; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/file-api/test_restart.py "$program" qt "$stage"
    python3 examples/file-api/test_restart.py "$program" chromium "$stage"
  done
  cmp "$RISC_RESULTS/$program/qt/qt.txt" "$RISC_RESULTS/$program/chromium/chromium.txt"
done
