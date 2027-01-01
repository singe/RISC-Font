#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py input)
export RISC_RESULTS
engine=${NEON_ENGINE:-chromium}
for phase in launch first second reopen empty eof cancel quoted long bindings; do
    copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/input/restart.py qt "$phase"
    python3 examples/input/restart.py "$engine" "$phase"
    cmp "$RISC_RESULTS/qt/$phase.txt" "$RISC_RESULTS/$engine/$phase.txt"
done
