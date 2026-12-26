#!/bin/sh
set -eu
cd "$(dirname "$0")"
CC="${RV_CLANG:-clang}"; LD="${RV_LLD:-ld.lld}"
"$CC" --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32 -Oz -ffreestanding -fno-builtin -fno-stack-protector -msmall-data-limit=0 -c shell.c -o shell.o
"$CC" --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32 -c startup.S -o startup.o
"$LD" --no-relax -T link.ld -o shell.elf startup.o shell.o
"$LD" --no-relax -T link.ld --oformat=binary -o shell.bin startup.o shell.o
"$CC" --version | head -1 > compiler.txt
wc -c shell.bin
