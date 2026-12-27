#!/bin/sh
set -eu
cd "$(dirname "$0")"
./with-font /usr/bin/python3 stress.py "$@"
