#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for stage in write read; do
  copy/with-font /usr/bin/python3 examples/upload/test_restart.py qt "$stage"
done
for stage in write read; do
  python3 examples/upload/test_restart.py chromium "$stage"
done
cmp examples/upload/evidence/qt.txt examples/upload/evidence/chromium.txt
