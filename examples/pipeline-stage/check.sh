#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for engine in qt chromium; do
  for stage in write read data tmp; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/pipeline-stage/test_restart.py qt "$stage"
    else
      python3 examples/pipeline-stage/test_restart.py chromium "$stage"
    fi
  done
done
for sheet in Pipeline Repeated; do
  cmp examples/pipeline-stage/${SPLICE_SUITE:-evidence}/qt/$sheet.txt examples/pipeline-stage/${SPLICE_SUITE:-evidence}/chromium/$sheet.txt
done
if [ "${SPLICE_SUITE:-evidence}" = evidence ]; then python3 examples/pipeline-stage/test_restart.py chromium demo; fi
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/pipeline-stage/test_edges.py
python3 examples/pipeline-stage/verify.py
