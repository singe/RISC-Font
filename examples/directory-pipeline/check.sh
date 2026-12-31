#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
export ENGINE=${ENGINE:-chromium}
for mode in write read audit; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/directory-pipeline/qt.py "$mode" 1
done
python3 examples/directory-pipeline/web.py write read audit demo
cmp examples/directory-pipeline/Pipeline.txt examples/directory-pipeline/evidence/"$ENGINE"/Pipeline.txt
cmp examples/directory-pipeline/evidence/qt/continued.txt examples/directory-pipeline/evidence/"$ENGINE"/Continued.txt
