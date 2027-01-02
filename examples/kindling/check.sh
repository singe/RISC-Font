#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py kindling)
export RISC_RESULTS
engine=${NEON_ENGINE:-chromium}
for phase in edit compile run repeat read reject recover tails tails2; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/kindling/restart.py qt "$phase"
    python3 examples/kindling/restart.py "$engine" "$phase"
    cmp "$RISC_RESULTS/qt/$phase.txt" "$RISC_RESULTS/$engine/$phase.txt"
done
