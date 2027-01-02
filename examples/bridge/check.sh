#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
RISC_RESULTS=$(python3 carbon/run_results.py bridge)
export RISC_RESULTS
if [ "$#" = 0 ]; then set -- tree legacy mixed empty full nonzero corrupt truncated live overflow guards boundary large; fi
for scenario do
    for phase in write read reopen; do
        if [ "$scenario" = legacy ] && [ "$phase" = write ]; then continue; fi
        copy/with-font "${QT_PYTHON:-/usr/bin/python3}" examples/bridge/restart.py qt "$scenario" "$phase"
        python3 examples/bridge/restart.py "${NEON_ENGINE:-chromium}" "$scenario" "$phase"
        cmp "$RISC_RESULTS/qt/$scenario-$phase.txt" "$RISC_RESULTS/${NEON_ENGINE:-chromium}/$scenario-$phase.txt"
        case "$scenario" in overflow|guards|boundary|large) break ;; corrupt|truncated|live) if [ "$phase" = read ]; then break; fi ;; esac
    done
    if [ "$scenario" = nonzero ]; then python3 examples/bridge/readback.py "$RISC_RESULTS/qt/nonzero-write.txt"; fi
done
