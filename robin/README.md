# RISC Font v1.23 · Round Robin

Open [the standalone demo](demo.html) and press **Run all three**. It fills guest file `f` with 1,524 bytes, then submits the following command.

    $ pump f | lower | tally
    1524 158276

The first number is the byte count. The second is the sum of the unsigned bytes after ASCII case conversion. Try `pump f | tally;` on the same file for the original sum of 113092. The difference of 45,184 corresponds to 1,412 uppercase letters gaining 32 each. This fixture is created by the demo or the test workload. A blank session has no file named f.

![Qt screenshot of the full three-stage run](evidence/robin.png)

## Three independent guests

The font contains three separately compiled RV32I routines. The guest [scheduler](scheduler.S) selects the next runnable task in circular order. Each has a private 256-byte stack. At cooperative calls the scheduler saves the return address and callee-saved registers on that stack and records its stack pointer. It skips exited tasks and tasks waiting for pipe data or space. Pipe operations wake the matching peer. Closing a writer lets its reader drain remaining bytes and see EOF.

| Task | Operation | Waits on the full file |
| --- | --- | --- |
| pump | Offers up to 96 bytes from the guest file into pipe A (128 bytes) | 11 full |
| lower | Reads up to 64 bytes, converts A–Z, writes into pipe B (64 bytes) | 12 empty, 23 full |
| tally | Reads up to 32 bytes and accumulates count and sum | 24 empty |

The middle program blocks in both directions. Aligned 32-byte transfers use eight word copies, with a separate path for tails. No intermediate file or full-size output buffer is needed. The supported compiled forms are `pump FILE | lower | tally`, `pump FILE | lower` and `pump FILE | tally`, without redirection. The two-task forms retain a 64-byte pipe. The scheduler is cooperative with fixed pipeline roles. It has no arbitrary process loader or preemption.

A separate mechanism pauses the whole guest at glyph boundaries. The run used 13 of 18 available glyph slices, each capped at 3,072 instructions. The font reports waits through outline points. The page shows live counters alongside a recorded trace from a diagnostic copy of the font. The [trace and tests](evidence/robin.json) include 12 intermediate checkpoints with three stack pointers, PC, active SP, task states and waits. Functional tests use the unmodified release font, checking 22 inputs in two spellings against GNU tr and a byte sum, including empty files and boundary sizes. They also exercise missing files, status and replay.

## Native Qt measurements

Elapsed time covers QTest key delivery and processing pending events. It excludes monitor refresh. Timings vary by machine and system load.

| Ordinary typing | Keys | Median | p95 | Over 20 ms |
| --- | ---: | ---: | ---: | ---: |
| v1.22 original suite | 1,020 | 5.42 ms | 9.47 ms | 6 |
| v1.23 original suite | 1,020 | 5.00 ms | 10.22 ms | 1 |
| v1.23 file workload | 1,734 | 8.10 ms | 12.97 ms | 7 |
| First spaced three-stage command alone | 22 | 9.87 ms | 11.27 ms | 0 |

The first three-stage semicolon took 244.39 ms. See [raw events](evidence/robin-keys.csv), command 17. The target is median ordinary typing below 20 ms. Execution and outliers are reported separately.

The checked-in programs in [tasks](tasks) can be regenerated from LLVM IR with `python3 compile_tasks.py` and libLLVM-17.so. The regular build uses the included binaries.

## Native editor

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Reproduce

Use Python 3.10+, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 build.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full distinct; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_volume.py
    python3 test_timeslice.py
    python3 test_pipeline.py
    python3 test_control.py
    python3 test_pressure.py
    python3 test_context.py
    python3 test_robin.py
    ./benchmark baseline
    ./benchmark robin100
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    ./with-font /usr/bin/python3 test_capacity.py pipeline
    ./with-font /usr/bin/python3 test_capacity.py pressure
    ./with-font /usr/bin/python3 test_capacity.py context
    ./with-font /usr/bin/python3 test_capacity.py robin
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
