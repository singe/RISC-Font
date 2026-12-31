#!/bin/sh
# Run each stage in a fresh process, with no font-specific persistence helper.
set -eu
cd "$(dirname "$0")"
RISC_RESULTS=$(python3 ../../carbon/run_results.py copy)
export RISC_RESULTS
for n in 1 2 3; do
    /usr/bin/python3 test_restart.py write "$n"
    /usr/bin/python3 test_restart.py read "$n"
    cmp ../../copy/Pipeline.txt "$RISC_RESULTS/qt/Pipeline.txt"
    cmp "$RISC_RESULTS/qt/saved.png" "$RISC_RESULTS/qt/reopened.png"
    if [ "$n" = 1 ]; then /usr/bin/python3 test_restart.py audit "$n"; fi
done
python3 report.py
