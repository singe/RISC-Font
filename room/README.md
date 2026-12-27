# RISC Font v1.18 · Breathing Room

[Interactive page](demo.html) · [Font](Room118.ttf) · [Normal sheet](Prompts.txt) · [Import sheet](Import.txt) · [BusyType commands](../busytype/README.md#commands)

Open the downloaded HTML. On a fresh sheet, choose **Fill a file** to write 1,524 bytes to f and read back 48 numbered rows. Scroll to line 47. Try **Replay**, then **New sheet** and **Try 128 characters**. **Run 100** and **Run Unix 44** each need their own blank sheet.

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Capacity

| Resource | v1.17 | v1.18 |
|---|---:|---:|
| File payload, bytes per file | 128 | 1,524 |
| File names | 8 | 8 |
| Command body, printable ASCII characters | 30 | 128 |
| Output rows per command, 32 cells each | 4 | 48 |
| Retained transcript rows | 176 | 176 |
| Pipe bytes | 128 | 128 |
| Slots per sheet | 100 | 100 |

Each started block of 30 characters costs a slot. Short commands still get 100 submissions. Twenty 128-character commands consume all 100 slots. The native typing prompt keeps the last five slots active. Use the import prompt for longer pastes in a fresh session.

The practical processing ceiling depends on the program. The shell has an 8,192 guest instruction budget and FreeType can stop a long glyph earlier. A full file can be displayed with cat. Sorting or filtering a file that large may exhaust the budget. Pipes still have three stages at most. Sort and uniq accept up to 16 input lines. The source command rejects scripts over 128 bytes. Terminal output clips after 48 rows and trailing empty rows are omitted. A failed render can leave a partial file write or an incomplete command. Start a fresh sheet after a failed commit. The guest filesystem lives in the renderer and is lost on reset.

## Implementation

- The guest linker relocates the file table to 0x9000 through 0xbfff. Each 1,536-byte record has a 12-byte name and length header. The TrueType interpreter maps these bytes to twilight points 14000 through 26287. The reader outline supplies 26,624 points. Files no longer need whole-volume checkpoint copies. Script input and transient pipe limits are checked separately.
- A bounded UART block write lets the RV32I guest send file-backed stdout without a byte-at-a-time guest loop. A separate 1,536-cell buffer holds output. The existing 256-line journal publishes up to five heading rows and 48 output rows before exposing the latest 176 lines.
- GSUB divides long commands into continuations and one final reader. Only the final reader submits the reassembled input. A reverse chaining substitution marks archived bodies one character at a time by checking the next glyph. This replaced the expensive scan for an archived terminator at each possible distance. The [first capacity run](evidence/initial-capacity.csv) measured 25.43 ms median typing before the reverse pass.

## Recorded tests

Qt 5 offscreen, 40 px full hinting. Times measure key delivery and Qt event processing. Screenshot assertions and physical display latency are outside the timer. Median typing below 20 ms was the target. Individual keys may exceed it.

| Workload | Ordinary keys | Median ms | p95 ms | Median semicolon ms |
|---|---:|---:|---:|---:|
| v1.17 original 100 | 1,020 | 6.48 | 10.60 | 42.01 |
| v1.18 original 100 | 1,020 | 4.86 | 8.80 | 37.20 |
| v1.18 file boundary | 1,689 | 10.83 | 17.60 | 83.12 |
| v1.18 twenty 128-character commands | 2,560 | 12.06 | 20.81 | 72.38 |

The original 100 produced 173 verified rows. The separate Unix suite checked rendered output and final exit status for 44 Linux comparisons across 100 steps. The capacity test read all 48 rows, tried appending to a full file and checked that the previous contents survived. Long input, replay, all eight filenames, rejection of a ninth file and the 176-row window have separate tests. These are tested bounds for this build, not proof of a theoretical maximum.

[Matched keys](evidence/comparison.csv) · [Unix results](evidence/unix-results.csv) · [Capacity samples](evidence/capacity-keys.csv) · [Long samples](evidence/long-keys.csv) · [Stress summary](evidence/stress.json)

## Reproduce

Use Python 3.10+, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 build.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full distinct; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_volume.py
    ./benchmark baseline
    ./benchmark room
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
