#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py hair-trigger)
export RISC_RESULTS
engine=${NEON_ENGINE:-chromium}
for phase in 0 1 2 3 4 5 6 7 8 9; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/hair-trigger/restart.py qt "$phase"
    python3 examples/hair-trigger/restart.py "$engine" "$phase"
    cmp "$RISC_RESULTS/qt/$phase.txt" "$RISC_RESULTS/$engine/$phase.txt"
done
python3 examples/hair-trigger/report.py "$RISC_RESULTS" "$engine"
