# RISC Font v1.19 · Timeslice

[Interactive page](demo.html) · [Font](Timeslice119.ttf) · [Normal sheet](Prompts.txt) · [Import sheet](Import.txt) · [BusyType commands](../busytype/README.md#commands)

Open the downloaded HTML. On a fresh sheet, choose **Process 1,524 bytes** to write 1,524 bytes to f, search it, rewrite V as Z into g and check 48 numbered rows. Scroll to line 47. Try **Replay**, then **New sheet** and **Try 128 characters**. **Run 100** and **Run Unix 44** each need their own blank sheet.

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## One command across several glyphs

The semicolon selects a reader and 17 continuation glyphs through GSUB. Each runs at most 24 blocks of 128 RV32I steps. The guest can therefore spend up to 55,296 steps on a command. Each slice runs synchronously. Nothing runs between renders. The extension consumes glyph IDs without using more command slots.

When a slice ends early in the computation, the hint program saves 5,712 values at twilight indices 26,288 through 31,999. These cover the CPU, working memory, output, input and loaded code. The next glyph checks the command and slice numbers before restoring the frame. The guest continues at its saved program counter. On completion the font publishes one journal entry and records the slice count. Remaining glyphs for that command skip execution. The preview reads the count from an invisible point.

## What passed

The original 100 commands produced 173 expected rows. All 44 Unix cases matched Linux output and exit status. Replay, clipped scrollback, 176 distinct rows, import, file capacity and maximum-length input also passed.

Sixteen appends filled f. The last V immediately precedes the final newline. The release font produced all 48 expected display rows. A second run with a read-only test glyph checked every byte of f and g against the input and GNU sed output before and after replay. See [slice counts and hashes](evidence/slices.json).

| Command | Slices | Semicolon ms | Result |
|---|---:|---:|---|
| wc f | 7 | 316 | 16 lines, 16 words, 1,524 bytes |
| grep -c V f | 10 | 417 | 2 matching lines |
| sed s/V/Z/g f > g | 12 | 496 | All V characters replaced |
| wc g | 7 | 307 | Same counts |
| cat g | 1 | 145 | 48 rows |

Qt 5 offscreen, 40 px full hinting. Timings include key delivery and event processing, excluding screenshot checks and physical display latency. The median met the 20 ms target. Some individual keys were slower.

| Workload | Ordinary keys | Median ms | p95 ms | Median semicolon ms |
|---|---:|---:|---:|---:|
| v1.18 original 100 rerun | 1,020 | 6.48 | 11.63 | 51.69 |
| v1.19 original 100 | 1,020 | 8.94 | 16.47 | 86.84 |
| File boundary | 1,689 | 8.94 | 13.77 | 83.44 |
| Full-file processing | 1,709 | 15.57 | 27.06 | 147.27 |
| Twenty 128-character commands | 2,560 | 12.76 | 31.43 | 95.65 |

[Matched keys](evidence/comparison.csv) · [Unix results](evidence/unix-results.csv) · [Processing](evidence/processing-keys.csv) · [Stress summary](evidence/stress.json)

## Limits

Each started block of 30 input characters consumes one of 100 slots. The maximum is 128 characters per command. Use the import sheet in a fresh session for pastes longer than five slots. The guest has eight files of 1,524 bytes each. Use file arguments for large inputs. Pipes hold 128 bytes, sort and uniq accept up to 16 lines, and output clips at 48 rows per command. Expensive programs can still exceed the slice or renderer budget. A failed write may leave partial data. Start a fresh sheet after a failed commit. Reset discards guest storage.

## Reproduce

Use Python 3.10+, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 build.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full distinct; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_volume.py
    python3 test_timeslice.py
    ./benchmark baseline
    ./benchmark timeslice
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
