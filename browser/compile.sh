#!/bin/sh
set -eu
"${ZIG:-zig}" c++ -target wasm32-wasi -mexec-model=reactor -std=c++17 -O3 -fno-exceptions -fno-rtti -DHB_NO_MT -DHB_NO_MMAP -DHB_NO_SETLOCALE -DHB_NO_GETENV -DHB_NO_ATEXIT -DHB_NO_AAT -DHB_NO_DRAW -DHB_NO_PAINT -I"$HB/src" hb.cc -Wl,--export=start -Wl,--export=setup -Wl,--export=shape -Wl,--export=count -Wl,-z,stack-size=1048576 -s -o hb.wasm
