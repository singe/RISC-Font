#!/bin/sh
# Exercise the original contracts against the editor font, keeping Carbon intact.
set -eu
cd "$(dirname "$0")/../.."
COMMON_FONT="$PWD/copy/RISCFont-v1.50.1.ttf"
TEST_FAMILY="RISC Font"
RISC_RESULTS=$(python3 carbon/run_results.py carbon)
export COMMON_FONT TEST_FAMILY RISC_RESULTS
cd tests/carbon
python3 unix.py
python3 test_native.py
./with-font /usr/bin/python3 test_qt.py unix
python3 test_common.py
python3 test_filesystem.py
python3 test_utilities.py
