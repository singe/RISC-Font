# RISC-Font v1.26 — Common Ground

Open [the standalone demo](demo.html) and click **Run job**. It writes 16 lines to the guest file f and submits `cat f | lower | grep hello`. Three mixed-case occurrences become matches, including one split across a 64-byte read and one just before the final newline. The font returns three complete lines spanning nine display rows, 276 bytes in total. The job uses 15 of 25 execution slices. Select **Count matches** and run again to check the result.

![Mixed pipeline in the native Qt editor](evidence/common.png)

| On the demo file | Expected result |
|---|---|
| lower f \| grep hello \| wc | 3 3 276 |
| pump f \| grep V \| tally | 180 14930 |
| cat f \| upper \| wc | 16 16 1524 |
| cat f \| lower \| grep absent | No output, status 1 |

## What runs in the font

The guest checks the stage list before launching a job. Pipelines containing pump, lower, upper or tally can also use cat, wc and literal grep in any position. The first stage reads a named file or redirected input. The final stage writes to the display. Use up to three stages and a single case-sensitive, non-option word for grep. Mixed jobs do not support output redirection or utility switches. Classic-only commands keep their previous implementation, including grep switches, sort, sed and uniq.

The registry binds cat to the compiled pump task. Two new RV32I routines in streams.S implement wc and grep. Each stage uses the same read and write callbacks and receives a pattern pointer and private workspace in a2 and a3. Two bounded pipes carry 128 and 64 bytes in a three-stage job. On the example above the producer and consumer waited 11 and 12 times on pipe A, and 23 and 24 times on pipe B. The scheduler resumes each context where it yielded. The last stage supplies the exit status.

Grep builds a prefix table and keeps its match position across reads. It buffers the current line so a late match can emit the entire line. Each task gets 2,048 bytes of twilight-backed memory in the new guest range 0xc000–0xd7ff. The prefix table starts at offset 1,600, leaving room for a line as long as the guest file. This trades 6 KiB of workspace for independent stages, including consecutive greps. Pipes hold only in-flight bytes. The 25-slice limit still applies, so expensive combinations may exhaust it.

## Results

The 100-command regression and 44 Unix comparisons passed. The mixed tests compare 276 ordered short-file combinations, 12 full-file cases and eight edge cases with reference outputs, including empty input, overlaps and missing final newlines. See [per-job results](evidence/common.json).

| Native Qt workload | Ordinary keys | Median ms | p95 ms | Above 20 ms |
|---|---:|---:|---:|---:|
| v1.25 regression | 1,020 | 4.65 | 7.35 | 1 |
| v1.26 regression | 1,020 | 4.47 | 6.98 | 0 |
| v1.26 mixed workload including file creation | 1,795 | 7.05 | 11.23 | 13 |
| Target pipeline alone | 26 | 9.12 | 11.01 | 0 |

These are single runs of Qt event processing, excluding monitor refresh. System load varies. The slowest ordinary key in the target command took 12.19 ms. Its semicolon took 405 ms, including guest execution. Raw samples are in evidence. To recompile the included task binaries from IR, run python3 compile_tasks.py with libLLVM-17.so available before building.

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
    python3 test_jobs.py
    python3 test_common.py
    ./benchmark baseline
    ./benchmark common100
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    ./with-font /usr/bin/python3 test_capacity.py pipeline
    ./with-font /usr/bin/python3 test_capacity.py pressure
    ./with-font /usr/bin/python3 test_capacity.py context
    ./with-font /usr/bin/python3 test_capacity.py robin
    ./with-font /usr/bin/python3 test_capacity.py jobs
    ./with-font /usr/bin/python3 test_capacity.py common
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
