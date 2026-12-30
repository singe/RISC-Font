#!/bin/sh
# Compile independent applications. Nothing here reads or modifies the TTF.
set -eu
cd "$(dirname "$0")/.."
for name in relay stamp probe; do
  python3 rfxpack.py --source wayfinder/"$name".c --output wayfinder/"$name".rfx
  python3 aout/encode.py wayfinder/"$name".rfx >wayfinder/"$name".txt
done
