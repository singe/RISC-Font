#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py stream-copy)
export RISC_RESULTS
for engine in qt chromium; do
  for stage in write read overwrite data tmp; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/stream-copy/test_restart.py qt "$stage"
    else
      python3 examples/stream-copy/test_restart.py chromium "$stage"
    fi
  done
done
cmp examples/stream-copy/fixtures/Relay.txt "$RISC_RESULTS/qt/Relay.txt"
for sheet in Relay Repeated; do
  cmp "$RISC_RESULTS"/qt/$sheet.txt "$RISC_RESULTS"/chromium/$sheet.txt
done
python3 examples/stream-copy/test_restart.py chromium demo
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/stream-copy/test_edges.py
python3 examples/stream-copy/verify.py
