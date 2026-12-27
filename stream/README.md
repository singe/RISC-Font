# RISC Font v1.20 · Stream

[Interactive page](demo.html) · [Font](Stream120.ttf) · [Prompt sheet](Prompts.txt) · [Import sheet](Import.txt) · [Shell commands](../busytype/README.md#commands)

Open the HTML and choose **Stream 1,524 bytes** on a fresh sheet. Sixteen guest writes populate f. The demo submits the following text as one command.

    cat f | grep V | wc;

The result is **2 2 180**. Two matching lines occupy 96 and 84 bytes including their newlines. The final V sits immediately before the last newline. Try these on the same sheet.

| Input | Expected output | What it checks |
|---|---|---|
| `cat f \| grep -v V \| wc;` | 14 14 1344 | Remaining bytes |
| `cat f \| grep 47 \| wc;` | 1 1 84 | Final line |
| `cat f \| grep -o V \| wc;` | 47 47 94 | Each occurrence on its own line |
| `cat f \| grep -v xyz \| wc;` | 16 16 1524 | All bytes pass through both links |

![Native Qt rendering of the full-file pipeline](evidence/pipeline.png)

## How the guest handles the pipes

The RV32I extension in [filters.S](filters.S) uses the shell's parsed stages. The assembler in [firmware.py](firmware.py) links into the pinned guest dispatch and output routines. The TrueType interpreter still runs the guest across up to 18 glyphs. No renderer changes or host shell are required.

1. **File-backed input.** For a large single write from cat, the guest passes a reference to the file record in the pipe header. The next stage reads the original bytes directly. Eligible readers are grep, sed, sort, uniq, head and cat without an output redirection on that reader. This avoids truncating the source while a reader holds it.
2. **Incremental counting.** When the following stage is bare wc, the guest routes span, character and string writes to four 32-bit values in the existing pipe. They hold lines, words, bytes and the current word boundary state. The state persists across writes and glyph suspensions. At the wc stage the guest prints the totals to its regular destination and sets the final status.
3. **Other connections.** The 128-byte materialized pipe remains available. For example, the test fixture's `cat f | grep V | cat` returns PIPE FULL because the final cat requires a buffered input. This release supports selected streaming paths. It does not schedule three independent processes.

A command still has a 55,296-step ceiling. Input is limited to 128 characters per command with 100 slots of 30 characters per sheet. The normal prompt handles up to five slots per paste. The guest has eight 1,524-byte files, up to three stages, 48 output rows per command and 176 visible rows. Sort and uniq accept up to 16 lines. Reset clears the volume. A failed write can leave partial data, so start a fresh sheet if execution stops.

## Measurements

Qt 5 offscreen at 40 px with full hinting. Each measurement includes key delivery and Qt event processing. Screenshot assertions and physical display delay are outside the timer. These are single runs subject to machine load.

| Workload | Ordinary keys | Median ms | p95 ms | Median semicolon ms |
|---|---:|---:|---:|---:|
| v1.19 original 100 rerun | 1,020 | 9.61 | 17.42 | 98.06 |
| v1.20 original 100 | 1,020 | 6.47 | 10.56 | 58.36 |
| Full-file pipelines | 1,766 | 13.00 | 20.02 | 119.82 |
| File boundary | 1,689 | 14.01 | 24.69 | 124.00 |
| Full-file processing | 1,709 | 8.94 | 19.32 | 104.60 |
| Twenty maximum-length commands | 2,560 | 12.17 | 24.05 | 85.36 |

The requested pipeline alone took 10 slices. Its 19 ordinary keys had a median of 16.80 ms. The semicolon took 285.96 ms. Across the pipeline workload, 89 of 1,766 ordinary keys reached or exceeded 20 ms.

The 100-command regression checks 173 rows. The Unix suite checks output and exit status for 44 cases. The extra pipeline test uses GNU programs as live references, normalizes wc padding, checks the release font's rendered counts and replays the command glyphs in reverse. Stage byte lengths in the JSON come from GNU reference outputs. Slice counts come from the release font.

[Pipeline comparisons](evidence/pipeline.json) · [Pipeline keystrokes](evidence/pipeline-keys.csv) · [Unix results](evidence/unix-results.csv) · [Matched timings](evidence/comparison.csv) · [Stress results](evidence/stress.json)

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
    ./benchmark baseline
    ./benchmark stream
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    ./with-font /usr/bin/python3 test_capacity.py pipeline
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
