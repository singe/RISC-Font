#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py upload)
export RISC_RESULTS
for stage in write read; do
  copy/with-font /usr/bin/python3 examples/upload/test_restart.py qt "$stage"
done
for stage in write read; do
  python3 examples/upload/test_restart.py chromium "$stage"
done
cmp "$RISC_RESULTS"/qt/qt.txt "$RISC_RESULTS"/chromium/chromium.txt
