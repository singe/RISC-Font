#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py scriptorium)
export RISC_RESULTS
engine=${NEON_ENGINE:-chromium}
for phase in queue snapshot bounds spin cancel limit edit run resume second read; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/scriptorium/restart.py qt "$phase"
    python3 examples/scriptorium/restart.py "$engine" "$phase"
    cmp "$RISC_RESULTS/qt/$phase.txt" "$RISC_RESULTS/$engine/$phase.txt"
done
