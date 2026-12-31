#!/bin/sh
# Run from a full checkout with Linux Qt and FreeType. Rebuild first if needed.
set -eu
cd "$(dirname "$0")"
RISC_RESULTS=$(python3 ../../carbon/run_results.py carbon)
export RISC_RESULTS
export PYTHONUNBUFFERED=1
python3 unix.py
python3 test_native.py
./with-font /usr/bin/python3 test_qt.py unix
python3 test_common.py
python3 test_filesystem.py
python3 test_paper.py
python3 test_documents.py
for t in division edges utilities overflow integrity timeslice budget codec; do
    python3 "test_$t.py"
done
./with-font /usr/bin/python3 test_qt.py
./benchmark baseline
./benchmark vm100
for i in '' -2 -3; do
    RUN_SUFFIX="$i" ./with-font /usr/bin/python3 test_capacity.py division
done
python3 report.py
python3 ../../carbon/page.py
node test_page.cjs
