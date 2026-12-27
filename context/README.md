# RISC Font v1.22 · Context Switch

[Interactive demo](demo.html) · [TrueType font](Context122.ttf) · [Prompt sheet](Prompts.txt) · [Import sheet](Import.txt) · [Command reference](../busytype/README.md#commands)

Choose **Run tally** on a blank sheet, then **Run lower**. The page types 16 commands to write a 1,524-byte guest file and submits each task pair using the same file. Open **Which stack is active?** and move through the recorded checkpoints. The live counters come from the final command glyph.

To start smaller, type these commands on a fresh sheet.

    echo Abc XYZ > f;
    pump f | tally;
    pump f | lower;

The first pipeline prints `8 571`. Its two numbers are the length and the sum of the unsigned bytes, including the final newline. The second prints `abc xyz`. The input file stays unchanged.

![Native Qt tally run](evidence/context.png)

## What changed

In [v1.21](../backpressure/README.md) a blocked writer called cat on its own stack. This version introduces a pair of independently resumable programs. The consumer starts first. Its initial read blocks immediately, so the very first switch already needs a saved continuation.

1. The producer offers up to 97 bytes per call. It fills a 64-byte pipe and suspends with the remainder of its offer still pending.
2. The reader resumes at its earlier read. Tally requests 37 bytes, so it takes 37 and 27 to drain a full batch. Lower reads up to 64. An empty open pipe suspends the consumer.
3. The writer resumes inside the same write. At end of input it closes the pipe and transfers control to the reader. A read returns zero only after the last byte is consumed. The reader returns to the shell.

For 1,524 bytes there are 23 full batches and a 52-byte tail. The guest records 23 full-pipe waits and 24 empty-pipe waits including the first read. These 47 blocking handoffs exclude initial dispatch, close and return to the shell. A glyph boundary and a task switch are different events. The TrueType checkpoint can interrupt either task or the switch itself.

| Guest command | Result | Glyph slices | Writer waits | Reader waits |
|---|---|---:|---:|---:|
| `pump f \| tally` | 1,524 bytes, sum 113,092 | 10 | 23 | 24 |
| `pump f \| lower` | 48 lowercase rows | 14 | 23 | 24 |

![Native Qt lowercase run](evidence/lower.png)

## Implementation

The [scheduler](scheduler.S) saves the return PC and s0 through s11 in a 64-byte frame. It stores the current stack pointer in the task record and loads the other task's stack pointer. Restoring the other frame and executing ret resumes its call site. Caller-saved registers follow the standard RV32I calling convention. The tasks share gp, tp, memory and the guest address space. This is cooperative switching at call boundaries, with no process isolation or timer preemption.

| Guest address | Use |
|---|---|
| 0x4640–0x467f | Dispatcher and task stack pointers, input file, pipe state and counters |
| 0x4680–0x46bf | 64-byte pipe |
| 0x4700–0x47ff | Producer stack |
| 0x4800–0x48ff | Consumer stack |

The existing [Timeslice](../timeslice/README.md) checkpoint already covers this RAM and the active CPU. The two wait counters are journaled at twilight indices 13800–13999 and exposed on invisible outline points 3 and 4. The renderer reads those points. The shell, scheduling, file access and program logic run in the font.

The font still uses 65,481 glyphs. The build option `--contexts` retains the data view of the old app catalogue and keeps only decoded instructions for resident code above 0x7800. This frees TrueType storage for more executable text. Earlier builds retain their original layout.

## Compiling tasks

The [producer](tasks/pump.ll), [counting consumer](tasks/tally.ll) and [lowercase consumer](tasks/lower.ll) are separate LLVM IR modules. [compile_tasks.py](compile_tasks.py) uses the LLVM 17 C API to emit RV32I objects and extracts relocation-free text. [firmware.py](firmware.py) links each checked-in binary into a separate executable region. From this directory, use the following to regenerate them with libLLVM-17.so installed.

    python3 compile_tasks.py
    git diff --exit-code -- tasks
    python3 build.py

The producer receives a file data pointer, length and blocking write callback. Consumers receive a blocking read callback in a2 and an output callback in a3. Tally reports two integers. Lower writes a byte span. The program returns a status in a0. Each task must fit its own stack, including callback and switch frames. The current dispatcher recognizes the two named pipelines with one file argument and no redirections. Existing shell programs use the older paths. Adding a task requires linking and registering it, then rebuilding the font.

## What the evidence establishes

[57 task runs](evidence/contexts.json) cover 19 inputs, including empty input, exact pipe boundaries, sizes on both sides of 37, 64 and 97 bytes, missing files and replay. The tests check the release font's counts, sums, wait counters and visible lowercase text against Python byte arithmetic and GNU tr. The input is counted again after the transformation. A second run uses a diagnostic copy with an unused glyph repurposed to expose saved memory after each non-final slice. It captured 22 snapshots with the active SP in both stack ranges and both saved pointers in their respective ranges. The page labels this trace separately from live results.

The experiment establishes a two-task scheduler with fixed roles. It does not establish arbitrary app pairing, a ready queue, independent address spaces or a Linux environment. Commands remain bounded by 18 slices of 3,072 guest steps, 128 input characters and 48 output rows. Guest files hold up to 1,524 bytes. A reset clears guest state.

## Native timings


Qt 5 offscreen, 40 px full hinting. The timer covers key delivery and event processing, excluding screenshot checks and physical screen latency. Semicolons execute synchronously. Runs are subject to machine load.

| Workload | Ordinary keys | Median ms | p95 ms | Median semicolon ms |
|---|---:|---:|---:|---:|
| v1.21 original 100 rerun | 1,020 | 7.90 | 12.13 | 75.08 |
| v1.22 original 100 | 1,020 | 5.01 | 8.49 | 51.79 |
| context | 1,722 | 8.34 | 22.40 | 93.47 |
| pressure | 1,768 | 9.63 | 27.61 | 102.32 |
| pipeline | 1,766 | 10.36 | 19.25 | 124.00 |
| processing | 1,709 | 12.54 | 21.23 | 127.47 |
| capacity | 1,689 | 10.37 | 20.22 | 115.06 |
| long | 2,560 | 13.71 | 26.66 | 83.93 |

The context workload includes file creation and both consumers. For the first tally, the median ordinary key took 18.60 ms and the semicolon took 250.61 ms. For lower the corresponding times were 10.13 ms and 294.69 ms. Individual keys sometimes exceeded the 20 ms target.

[Context samples](evidence/context-keys.csv) · [100-command comparison](evidence/comparison.csv) · [Unix suite](evidence/unix-results.csv) · [Stress results](evidence/stress.json)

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
    ./benchmark baseline
    ./benchmark context100
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    ./with-font /usr/bin/python3 test_capacity.py pipeline
    ./with-font /usr/bin/python3 test_capacity.py pressure
    ./with-font /usr/bin/python3 test_capacity.py context
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
