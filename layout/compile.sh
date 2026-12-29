#!/bin/sh
set -eu
mkdir -p obj
hb_pid=
if [ ! -f obj/hb.o ]; then
 "$ZIG" c++ -target wasm32-wasi -O3 -std=c++17 -fno-exceptions -fno-rtti -DHB_NO_MT -DHB_NO_MMAP -DHB_NO_SETLOCALE -DHB_NO_GETENV -DHB_NO_ATEXIT -DHB_NO_AAT -DHB_NO_DRAW -DHB_NO_PAINT -ffunction-sections -fdata-sections -c "$HB/src/harfbuzz.cc" -o obj/hb.o &
 hb_pid=$!
fi
compile(){
 clang-19 --target=wasm32-wasi --sysroot="$SYS" -mllvm -wasm-enable-sjlj -fwasm-exceptions -O3 -ffunction-sections -fdata-sections -I"$F/include" -I"$HB/src" "$@"
}
for name in base/ftbase base/ftinit base/ftsystem base/ftdebug base/ftmm base/ftbitmap base/ftglyph base/ftbbox truetype/truetype sfnt/sfnt psnames/psnames smooth/smooth raster/raster gzip/ftgzip; do
 obj=obj/${name##*/}.o
 if [ ! -f "$obj" ]; then
  compile -DFT2_BUILD_LIBRARY '-DFT_CONFIG_MODULES_H="modules.h"' -I../web -c "$F/src/$name.c" -o "$obj"
 fi
done
if [ -n "$hb_pid" ]; then wait "$hb_pid"; fi
compile -c layout.c -o obj/layout.o
wasm-ld-19 --no-entry --gc-sections --strip-all --export-memory -z stack-size=2097152 --initial-memory=8388608 --max-memory=268435456 --export=reserve --export=setup --export=draw --export=info obj/*.o "$SYS/lib/wasm32-wasi/libsetjmp.a" "$SYS/lib/wasm32-wasi/libc.a" "$SYS/lib/llvm-19/lib/clang/19/lib/wasi/libclang_rt.builtins-wasm32.a" -o layout.wasm
