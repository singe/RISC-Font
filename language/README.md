# RISC-Font v1.29 — Common Language

Open [the self-contained demo](demo.html) and choose **Run job**. The first run writes 16 records to f, filling all 1,524 bytes. The default pipeline

    cat f | cut -d: -f2 | lower;

prints amber, coral, olive and azure four times. Change the last stage to wc and run again to get `16 16 96`. The semicolon submits a command in the editor. The preset handles it for you. Use a fresh sheet to switch datasets.

## Where the code runs

[cut.c](tasks/cut.c) becomes 600 bytes of RV32I code at build time. The font contains the shell, the compiled stage, the cooperative scheduler and the emulator. When the renderer hints the execution glyphs, the guest resolves the stage name and calls its entry point with read, write, arguments and private scratch in a0 through a3. The browser supplies the renderer and display. It has no cut implementation.

This version adds 816 executable bytes in total. The font occupies 31,475 glyph IDs, the same as v1.28. The decoder has room for another 3,876 bytes if every new instruction is unique. See [the ROM budget](pool.json). The limits remain 101 command slots, 128 characters per command, 176 visible history rows and 27 execution slices per command.

## Utility contract

Use -f N for a single field from 1 to 1525, -d X for one delimiter byte (default TAB), and -s to omit lines without a delimiter. Attached forms work. There are no ranges, field lists or CSV quoting. A missing field on a delimited line produces an empty line. A malformed option returns 2. The last stage determines pipeline status.

The utility reads in 64-byte chunks through the bounded pipe and buffers the input in private memory before compacting it in place. This fits one full file. The implementation does not provide unbounded streaming. The [mask example](examples/mask.c) shows how to emit each chunk immediately.

## Adding another program

Copy examples/mask.c to tasks/mask.c, run the first two build commands below and open the rebuilt font in a fresh session. Try `echo Test123 > f;` and `cat f | mask X | lower;` to get `testxxx`. Remove tasks/mask.c and tasks/mask.bin and rebuild to return to the release. test_sdk.py does this in an isolated copy.

Use a unique lowercase alphabetic filename and matching function name. Keep the signature and parameter names in the example. [stage.h](tasks/stage.h) defines two callbacks, a null-terminated argument vector and 1,792 bytes of scratch per stage. Drain input to EOF even on errors. The guest resolves a first-stage file operand. No runtime loader or libc is included.

GCC preprocesses and type-checks the source. [stagecc.py](stagecc.py) translates a limited C subset via pycparser into LLVM IR. Use unsigned locals, byte pointers, simple indexing, assignment, arithmetic, comparisons, if, while and return. Use separate statements for updates and temporary pointers for nested indexing. Avoid signed arithmetic, helper calls, globals and allocation. LLVM 17 generates relocation-free RV32I machine code. Verify new programs against a native reference before relying on them.

## Verification

The standard suites cover 100 sequential commands with 173 transcript rows, 44 Linux output and status comparisons and 296 mixed pipeline comparisons. The new tests add 70 native C comparisons against GNU cut and 34 guest checkpoints including file readback, replay, append, empty fields and errors. The fixture places a delimiter at byte offset 63 to exercise a read boundary.

### Timing

Linux Qt 5 offscreen, ordinary keys only. Each row is a single run. Submission includes execution and is measured separately.

| Workload | Keys | Median ms | p95 ms | Keys ≥20 ms | Median submit ms |
|---|---:|---:|---:|---:|---:|
| v1.28 standard | 1020 | 8.82 | 19.78 | 50 | 84.33 |
| v1.29 standard | 1020 | 10.79 | 18.66 | 38 | 98.18 |
| v1.29 file creation and cut tests | 1793 | 16.07 | 34.08 | 649 | 146.05 |
| Just the first cut pipeline | 27 | 13.55 | 18.08 | 1 | 159.00 |
| Full cut workload with competing tests | 1793 | 22.19 | 45.66 | 1134 | 216.05 |

The 20 ms median target holds in isolation. Long inputs have a substantial tail. The first pipeline is command 17 of the larger workload. The earlier concurrent run is preserved in evidence/concurrent-keys.csv. The v1.28 run partially overlapped an SDK rebuild, so avoid attributing the difference between versions to a specific code change. These are editor event times, not browser or physical display timings.

## Native editor

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Reproduce

Use Python 3.12, pycparser 3, GCC, libLLVM-17.so, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 compile_tasks.py
    python3 build.py
    python3 test_codec.py
    python3 test_budget.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full distinct; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_volume.py
    python3 test_timeslice.py
    python3 test_pipeline.py
    python3 test_pressure.py
    python3 test_robin.py
    python3 test_common.py
    python3 test_pairs.py
    python3 test_cut.py
    python3 test_sdk.py
    ./benchmark baseline
    ./benchmark language100
    ./with-font /usr/bin/python3 test_capacity.py cut
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
