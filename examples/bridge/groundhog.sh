#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
: "${RISC_RESULTS:=$(python3 carbon/run_results.py bridge)}"
export RISC_RESULTS
python3 examples/bridge/generations.py "$@"
