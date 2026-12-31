#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py directory-pipeline)
export RISC_RESULTS
export ENGINE=${ENGINE:-chromium}
for mode in write read audit; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/directory-pipeline/qt.py "$mode" 1
done
python3 examples/directory-pipeline/web.py write read audit demo
cmp examples/directory-pipeline/Pipeline.txt "$RISC_RESULTS/qt/Pipeline.txt"
cmp "$RISC_RESULTS/qt/Pipeline.txt" "$RISC_RESULTS"/"$ENGINE"/Pipeline.txt
cmp "$RISC_RESULTS"/qt/continued.txt "$RISC_RESULTS"/"$ENGINE"/Continued.txt
