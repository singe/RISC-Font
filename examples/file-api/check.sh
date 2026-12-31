#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for program in relay probe stamp; do
  for stage in write read; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/file-api/test_restart.py "$program" qt "$stage"
    python3 examples/file-api/test_restart.py "$program" chromium "$stage"
  done
  cmp "examples/file-api/${RESULT_DIR:-evidence}/$program/qt.txt" "examples/file-api/${RESULT_DIR:-evidence}/$program/chromium.txt"
done
