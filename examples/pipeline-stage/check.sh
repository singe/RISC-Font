#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py pipeline-stage)
export RISC_RESULTS
for engine in qt chromium; do
  for stage in write read data tmp; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/pipeline-stage/test_restart.py qt "$stage"
    else
      python3 examples/pipeline-stage/test_restart.py chromium "$stage"
    fi
  done
done
if [ "${SPLICE_SUITE:-evidence}" = evidence ]; then
  cmp examples/pipeline-stage/fixtures/Pipeline.txt "$RISC_RESULTS/qt/Pipeline.txt"
fi
for sheet in Pipeline Repeated; do
  cmp "$RISC_RESULTS"/qt/$sheet.txt "$RISC_RESULTS"/chromium/$sheet.txt
done
if [ "${SPLICE_SUITE:-evidence}" = evidence ]; then python3 examples/pipeline-stage/test_restart.py chromium demo; fi
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/pipeline-stage/test_edges.py
python3 examples/pipeline-stage/verify.py
