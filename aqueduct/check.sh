#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for engine in qt chromium; do
  if [ "$engine" = chromium ]; then python3 neon/build.py; fi
  for stage in write read overwrite data tmp; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" aqueduct/test_restart.py qt "$stage"
    else
      python3 aqueduct/test_restart.py chromium "$stage"
    fi
  done
done
for sheet in Relay Repeated; do
  cmp aqueduct/evidence/qt/$sheet.txt aqueduct/evidence/chromium/$sheet.txt
done
python3 aqueduct/test_restart.py chromium demo
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" aqueduct/test_edges.py
python3 aqueduct/verify.py
