#!/bin/sh
# Build the unchanged FreeType source modules and thin renderer bridge.
set -eu
cd "$(dirname "$0")"
: "${FT_SOURCE:?Set FT_SOURCE to an extracted, unmodified FreeType 2.13.3 source tree}"
: "${WASI_SYSROOT:?Set WASI_SYSROOT to the WASI libc sysroot, e.g. /usr on Debian}"
: "${WASM_BUILTINS:?Set WASM_BUILTINS to libclang_rt.builtins-wasm32.a}"
CC=${CLANG:-clang-19}
LD=${WASM_LD:-wasm-ld-19}
RESOURCE=${CLANG_RESOURCE_DIR:-$("$CC" --print-resource-dir)}
F=$FT_SOURCE
mkdir -p objects
for src in src/base/ftbase.c src/base/ftinit.c src/base/ftsystem.c src/base/ftdebug.c src/base/ftmm.c src/base/ftbitmap.c src/base/ftglyph.c src/base/ftbbox.c src/truetype/truetype.c src/sfnt/sfnt.c src/psnames/psnames.c src/smooth/smooth.c src/raster/raster.c src/gzip/ftgzip.c; do
 "$CC" --target=wasm32-wasi --sysroot="$WASI_SYSROOT" -resource-dir="$RESOURCE" -mllvm -wasm-enable-sjlj -fwasm-exceptions -O2 -ffunction-sections -fdata-sections -DFT2_BUILD_LIBRARY '-DFT_CONFIG_MODULES_H="modules.h"' -I"$PWD" -I"$F/include" -c "$F/$src" -o "objects/$(basename "$src" .c).o"
done
"$CC" --target=wasm32-wasi --sysroot="$WASI_SYSROOT" -resource-dir="$RESOURCE" -mllvm -wasm-enable-sjlj -fwasm-exceptions -O2 -ffunction-sections -fdata-sections -I"$F/include" -c bridge.c -o objects/bridge.o
"$LD" --no-entry --gc-sections --strip-all --export-memory -z stack-size=1048576 --initial-memory=8388608 --max-memory=33554432 \
 --export=boot --export=draw_font --export=font_ptr --export=coords_ptr --export=screen_ptr --export=state_ptr --export=bitmap_ptr --export=get_committed --export=get_width --export=get_height --export=get_major --export=get_minor --export=get_patch \
 objects/*.o "$WASI_SYSROOT/lib/wasm32-wasi/libsetjmp.a" "$WASI_SYSROOT/lib/wasm32-wasi/libc.a" "$WASM_BUILTINS" -o freetype-risc.wasm
