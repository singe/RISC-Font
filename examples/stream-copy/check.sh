#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for engine in qt chromium; do
  if [ "$engine" = chromium ]; then python3 neon/build.py; fi
  for stage in write read overwrite data tmp; do
    if [ "$engine" = qt ]; then
      copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/stream-copy/test_restart.py qt "$stage"
    else
      python3 examples/stream-copy/test_restart.py chromium "$stage"
    fi
  done
done
for sheet in Relay Repeated; do
  cmp examples/stream-copy/evidence/qt/$sheet.txt examples/stream-copy/evidence/chromium/$sheet.txt
done
python3 examples/stream-copy/test_restart.py chromium demo
copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/stream-copy/test_edges.py
python3 examples/stream-copy/verify.py
