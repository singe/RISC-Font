# RISC-Font v1.29.1 — Toolchain

Open [the standalone demo](demo.html) and select **Run job**. It writes a 1,524-byte file and runs the following command in the font.

    cat f | cut -d: -f2 | lower;

The 16 results repeat amber, coral, olive and azure. Choose **Count fields** and **Run job** to replace lower with wc. Expect `16 16 96`. The first command uses 10 of 27 execution slices and the second uses 9. The semicolon submits a command in the editor. The presets submit it for you.

## From a C file to a glyph

[cut.c](tasks/cut.c) is byte-identical to the v1.29 source. This release uses Clang 18.1.6 and LLD from Zig 0.13.0. Clang optimizes a pair of shifts and an addition into a multiplication by ten when parsing field numbers. Base RV32I lacks a multiply instruction, so the linker pulls in __mulsi3 from the compiler runtime. The resulting image is 788 bytes, including that helper. See [Zig's license](Zig-LICENSE.txt).

At build time [compile_tasks.py](compile_tasks.py) runs the compiler with a declaration to check the stage signature. It checks the linked ELF32 entry point, flags, sections, relocations and instruction width, then compares two links 4 KiB apart to catch address dependencies. The packer reads the executable bytes directly. [test_toolchain.py](test_toolchain.py) separately compiles the original file directly and requires byte-for-byte equivalence. No C parser, IR generator or instruction rewriter is needed in this path. The four existing LLVM IR utilities retain their pinned binaries. To regenerate those separately, run rebuild_ir.py with libLLVM-17.so available.

The font stores the guest code in its decoded ROM. The renderer executes the TrueType hint program, which emulates the guest CPU, shell, scheduler, pipes and files. Neither the compiler nor JavaScript runs a utility on behalf of the guest. Command limits remain 101 slots, 128 characters per command, 176 scrollback rows and 1,524 bytes per file.

| Resource | v1.29 | v1.29.1 |
|---|---:|---:|
| cut bytes | 600 | 788 |
| All executable bytes | 24,000 | 24,188 |
| Additional bytes if every instruction is unique | 3,876 | 3,744 |
| Occupied glyph IDs | 31,475 | 31,475 |
| TTF bytes | 3,708,932 | 3,709,416 |

## Build

Run inside the toolchain directory of the full repository on Linux. Use Python 3.12. The first command installs a pinned Clang distribution. If a different zig is already on PATH, set RVCC to 'python3 -m ziglang cc' to select the Python package.

    python3 -m pip install ziglang==0.13.0 fonttools pillow
    python3 compile_tasks.py
    python3 build.py
    python3 page.py

The generated files are Toolchain1291.ttf and demo.html. The page reads the checked-in evidence. Rerun the benchmarks below to measure a local build. Font and HTML generation use shared sources in the parent repository.

An equivalent direct invocation for cut, with zig on PATH, is

    zig cc -target riscv32-freestanding -mcpu=generic_rv32 -Oz -mno-relax \
      -ffreestanding -fno-stack-protector -fno-sanitize=all \
      -Wl,-T,stage.ld -Wl,-e,cut -Wl,--gc-sections tasks/cut.c -o cut.elf

The verified driver is zig cc. RVCC also accepts an external Clang or RISC-V GCC driver and RVLIB can specify a matching RV32I/ILP32 runtime archive. These alternative installations are unverified. They must produce self-contained text for the same guest ABI.

## Write another stage

Copy [examples/mask.c](examples/mask.c) to tasks/mask.c, rerun compile_tasks.py and build.py, and start a new session. Try `echo Test123 > f;` followed by `cat f | mask X | lower;` to get `testxxx`. The SDK test builds this example in a disposable copy. The release keeps the same utility list as v1.29.

Use a unique lowercase alphabetic filename with a matching function name. Follow [stage.h](tasks/stage.h). The four arguments are read, write, a null-terminated argument vector and 1,792 private scratch bytes. The final stage supplies the exit status. Drain the pipe even on error. Code may use helpers, loops and local C data structures. Keep stack use small. The linker must leave only executable text. There is no operating system, libc, dynamic loader or writable global data segment. Compiling successfully alone cannot guarantee a stage will fit in the font or complete in 27 slices.

cut accepts one field number from 1 to 1525, one delimiter byte (TAB by default) and optional -s. It buffers the file in scratch. mask demonstrates immediate chunk-by-chunk output.

## Tests and timings

The three standard checks cover 100 sequential commands with 173 rows, 44 Linux output and status comparisons and 296 mixed pipeline cases. Extra checks cover 70 host comparisons against GNU cut, 34 guest checkpoints including byte-level readback and replay, ELF validation and a separate C stage.

See [the timing table](evidence/timings.md) for the sequential offscreen Qt 5 measurements. The field pipeline is command 17 of the full-file workload. Submission keys include execution and are reported separately. These timings measure Qt key handling and event processing. Browser rendering and monitor latency are outside that measurement.

## Native editor

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Reproduce

Use Python 3.12, ziglang 0.13.0, GCC, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 compile_tasks.py
    python3 build.py
    python3 test_codec.py
    python3 test_budget.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_timeslice.py
    python3 test_robin.py
    python3 test_common.py
    python3 test_cut.py
    python3 test_sdk.py
    python3 test_toolchain.py
    ./benchmark baseline
    ./benchmark toolchain100
    ./with-font /usr/bin/python3 test_capacity.py cut
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.

For a separate live check, install Playwright for Python and set CHROMIUM to a local Chromium executable before running python3 test_browser.py.
