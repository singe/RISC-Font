#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py multi-stage)
export RISC_RESULTS
for engine in qt chromium; do
  for stage in write read data tmp repeat; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/multi-stage/test_restart.py qt "$stage"
    else
      python3 examples/multi-stage/test_restart.py chromium "$stage"
    fi
  done
done
cmp examples/multi-stage/fixtures/Pipeline.txt "$RISC_RESULTS/qt/Pipeline.txt"
for sheet in Pipeline Repeated; do
  cmp "$RISC_RESULTS"/qt/$sheet.txt "$RISC_RESULTS"/chromium/$sheet.txt
done
python3 examples/multi-stage/test_restart.py chromium demo
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/multi-stage/test_edges.py
python3 examples/multi-stage/verify.py
