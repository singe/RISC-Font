#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for stage in write read; do
  copy/with-font /usr/bin/python3 examples/upload/test_restart.py --files qt "$stage"
done
for stage in write read; do
  python3 examples/upload/test_restart.py --files chromium "$stage"
done
cmp examples/executables/evidence/qt.txt examples/executables/evidence/chromium.txt
