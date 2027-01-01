#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py fine)
export RISC_RESULTS
engine=${NEON_ENGINE:-chromium}
for phase in create edit discard reopen save verify full original recover retry readback limits lines literals paths; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/fine/restart.py qt "$phase"
    python3 examples/fine/restart.py "$engine" "$phase"
    cmp "$RISC_RESULTS/qt/$phase.txt" "$RISC_RESULTS/$engine/$phase.txt"
done
