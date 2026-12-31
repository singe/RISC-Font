#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for engine in qt chromium; do
  for stage in write read data tmp repeat; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/multi-stage/test_restart.py qt "$stage"
    else
      python3 examples/multi-stage/test_restart.py chromium "$stage"
    fi
  done
done
for sheet in Pipeline Repeated; do
  cmp examples/multi-stage/evidence/qt/$sheet.txt examples/multi-stage/evidence/chromium/$sheet.txt
done
python3 examples/multi-stage/test_restart.py chromium demo
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/multi-stage/test_edges.py
python3 examples/multi-stage/verify.py
