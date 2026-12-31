#!/bin/sh
# Compile independent applications. Nothing here reads or modifies the TTF.
set -eu
cd "$(dirname "$0")/../.."
for name in relay stamp probe; do
  python3 tools/rfxpack.py --source examples/file-api/"$name".c --output examples/file-api/"$name".rfx
  python3 examples/executables/encode.py examples/file-api/"$name".rfx >examples/file-api/"$name".txt
done
