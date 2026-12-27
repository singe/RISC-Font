# RISC-Font v1.28 — Type Economy

Open [the standalone demo](demo.html) and expand **34,031 glyphs reclaimed**. Type A and then B in the character field. You will see the same five IDs in a different order. The inspector shapes a separate sample through the font's GSUB tables. It leaves the running guest alone.

To test the shell, select **Run job**, **Count g**, then **Read g**. The first button writes the 1,524-byte fixture and submits `cat f | lower | grep hello > g;`. The next two submit `wc g;` and `cat g;`. The count should be **3 3 276**. See [Redirect](../redirect/README.md) for the twelve pipeline stages and their limits.

## Glyph budget

The total comes from each compiled font's maxp table. The category counts come from the generator dimensions.

| Category | v1.27 | v1.28 | Reclaimed |
|---|---:|---:|---:|
| Input and length writers | 41,006 | 15,150 | 25,856 |
| Readers | 3,030 | 202 | 2,828 |
| Display tiles | 17,776 | 12,120 | 5,656 |
| Execution continuations | 2,626 | 2,626 | 0 |
| Other glyphs, including GSUB intermediates | 1,068 | 1,377 | −309 |
| **Used** | **65,506** | **31,475** | **34,031** |
| **Available out of 65,535** | **29** | **34,060** | |

This saves 51.95% of the previously occupied IDs. The executable ROM pool is unchanged. The TTF grows from 3,610,140 to 3,707,124 bytes. Longer glyph programs increase glyf by 476,421 bytes. Savings elsewhere include 136,124 bytes in loca and 100,256 bytes in GSUB. See [measured sizes](evidence/table-sizes.json).

## What changed inside the font

Each of 101 command slots has 29 character columns. Previously a byte used three digits with 5, 5 and 4 choices, requiring fourteen distinct writer IDs at each position. Now it uses five distinct IDs in one of 120 orders. GSUB assigns the slot and column and emits the permutation. For example, numbering writers from zero, A uses 1 2 3 0 4 and B uses 1 2 3 4 0. The same scheme encodes the length of a completed chunk in a thirtieth column. Only two reader IDs per slot remain, one for the end of a command and one for an internal split.

The TrueType writers shift their three-bit indices into a rolling fifteen-bit word in twilight memory. A second coordinate tags the slot and counts arrivals. The reader uses a folded eight-bit index to find a candidate byte in scratch storage. It compares the full word before accepting the byte. The codebook selects one order per index. Of 120 orders, 94 encode printable ASCII characters, reserving the semicolon for submission. The decoder clears its table before entering the guest. A full retry displaces five earlier tokens.

The encoding relies on ordered glyph execution. Each writer ID occurs once per column on the first render. A renderer that reorders, skips or disables hint programs can give different results. The test target is the supplied Qt/FreeType setup. Completed text must remain intact.

Display tiles now hold six rows of eight characters. Each slot has 30 bands of four tiles, with just two visible lines in the last band. Repeating each band on all intersecting lines lets scrolling clip any subset of those lines. Larger tiles were slower in the Qt tests. The [exploratory samples](evidence/tile-probes.csv) used the five-writer prototype before length compression and the short input sequence `hi;echo hi;ls;`. They informed the tile choice and do not establish a universal renderer limit.

## Verification

The font retained 101 slots, a 128-character command limit, 176 scrollback rows, 27 execution slices, and 1,524 bytes per file. Tests covered 100 sequential commands, 44 Linux reference comparisons and 296 mixed pipelines. Additional tests covered the 168 compiled combinations, 24 file checkpoints and all 144 ordered stage pairs at both short and full input sizes. The codec test checks all 120 permutations, 29 lengths and ten missing-writer retries.


## Typing measurements

Qt offscreen event processing in milliseconds, excluding display refresh. A semicolon includes command execution and is measured separately. The first three rows were repeated serially after the other workload tests stopped. The initial runs are included for comparison.

| Workload | Ordinary keys | Median | p95 | Over 20 ms | Median semicolon |
|---|---:|---:|---:|---:|---:|
| v1.27 regression | 1,020 | 4.47 | 7.76 | 1 | 51.91 |
| v1.28 regression | 1,020 | 5.55 | 9.12 | 0 | 53.76 |
| v1.28 file setup and mixed jobs | 1,880 | 9.39 | 16.63 | 37 | 86.13 |
| Initial v1.27 regression | 1,020 | 4.99 | 11.72 | 1 | 54.71 |
| Initial v1.28 regression | 1,020 | 5.74 | 9.51 | 6 | 56.36 |
| Initial v1.28 file setup and mixed jobs | 1,880 | 9.29 | 22.41 | 192 | 94.69 |
| Twenty 128-character commands | 2,560 | 14.87 | 23.66 | 373 | 99.30 |

The slowest ordinary key in the repeated regression took 18.71 ms. Workload and scheduling affect the tail, especially during concurrent tests. These figures describe the test machine. They establish a median below 20 ms across the measured workloads. Individual keys can take longer. Raw events are in evidence. The separate runs use baseline, economy100 and common filenames. An initial- prefix identifies the earlier samples.

## Native editor

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Reproduce

Use Python 3.10+, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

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
    python3 test_control.py
    python3 test_pressure.py
    python3 test_context.py
    python3 test_robin.py
    python3 test_jobs.py
    python3 test_common.py
    python3 test_redirect.py
    python3 test_pairs.py
    python3 test_full_pairs.py
    ./benchmark baseline
    ./benchmark economy100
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
