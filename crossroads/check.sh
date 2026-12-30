#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export ENGINE=${ENGINE:-chromium}
for mode in write read audit; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" crossroads/qt.py "$mode" 1
done
python3 crossroads/web.py write read audit demo
cmp crossroads/Pipeline.txt crossroads/evidence/"$ENGINE"/Pipeline.txt
cmp crossroads/evidence/qt/continued.txt crossroads/evidence/"$ENGINE"/Continued.txt
