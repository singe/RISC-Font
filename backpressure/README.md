# RISC Font v1.21 · Backpressure

[Interactive page](demo.html) · [Font](Backpressure121.ttf) · [Prompt sheet](Prompts.txt) · [Import sheet](Import.txt) · [Shell commands](../busytype/README.md#commands)

Open the downloaded HTML and choose **Run grep V**. The page writes 16 lines to f using guest commands and submits the following text.

    cat f | grep V | cat;

The two matching lines are 96 and 84 bytes including their newlines. The font wraps them across six rows. The first 128-byte block ends 32 bytes into the second line. After cat consumes the block, grep resumes on the next byte and eventually leaves a 52-byte tail. The last V sits immediately before the final newline.

![Qt rendering of the two matching lines](evidence/pressure.png)

Choose **Pass all 1,524 bytes** to use the same file with a pattern absent from the fixture. The inverted selection returns all 48 rows.

    cat f | grep -v xyz | cat;

## Where the producer stops

The RV32I [dispatcher and writer](filters.S) reuse the two 128-byte pipe records in the pinned shell. The first cat lends its input file to grep as in [v1.20](../stream/README.md). When the last stage is a bare cat writing to the terminal, the dispatcher tags its input pipe with type 3. Character, string and span writes all enter the same blocking writer.

On reaching exactly 128 bytes, the writer preserves its source position, end pointer and pipe on the guest stack or in saved registers. It switches stdin to the full pipe and stdout to the display. It calls the existing ROM cat filter at 0x1b18, restores the producer's streams, empties the pipe and continues. At EOF, ordinary command dispatch runs the final cat on the remaining bytes, even if that tail is empty. The font's [Timeslice checkpoint](../timeslice/README.md) can suspend this whole call stack between glyphs.

The guest increments a pipe counter after each full drain. The hint program journals it in twilight points 13700–13799 and exposes it on the third point of the invisible continuation outline. The page reads both drain and slice counts from the font. Tail sizes in the demo use the known fixture lengths. The page supplies keystrokes and checks the output. The guest selects the lines and performs the transfers.

## Selected results

| Pipeline | GNU bytes | Full drains | Tail | Slices |
|---|---:|---:|---:|---:|
| cat f → grep V → cat | 180 | 1 | 52 | 11 |
| cat f → grep -v xyz → cat | 1,524 | 11 | 116 | 17 |
| cat f → grep -v V → cat | 1,344 | 10 | 64 | 16 |
| cat f → head -n 8 → cat | 768 | 6 | 0 | 6 |
| cat f → sed s/V/Z/g → cat | 1,524 | 11 | 116 | 18 |
| cat f → cat | 1,524 | 11 | 116 | 7 |

The [control](evidence/control.json) uses the same input text with each release. The [22 checks](evidence/pressure.json) compare the release font's rendered rows and full-drain counters against GNU output, including 127, 128, 129, 255, 256 and 257 bytes, repeated commands and reverse replay. Byte lengths come from the reference output. The 100-command regression checks 173 rows. The separate Unix suite checks output and status for 44 Linux cases.

## Limits

The consumer runs synchronously when the producer fills the pipe. This implementation supports a final bare cat writing to the display. It cannot schedule arbitrary pairs of compiled programs. The existing incremental wc path and borrowed file inputs remain available. Other connections still buffer 128 bytes. For example, cat f piped to grep V and then sort still produces PIPE FULL on this fixture.

Each command gets 18 slices of up to 3,072 guest steps. The full-file substitution above used all 18. A more expensive pattern can exceed the limit. The sheet accepts 100 slots of 30 input characters, with a maximum of 128 characters per command. For pastes longer than five slots, use the import sheet in a fresh session. The guest retains eight 1,524-byte files and up to 176 visible rows, with 48 output rows per command. Reset discards guest storage. Restart after interrupted writes because a partial update can survive a failed command.

## Typing latency

Native Linux Qt 5 at 40 px with full hinting. The timer covers key delivery and event processing. Screenshot checks and physical display latency are excluded. The median target applies to ordinary keys. Each semicolon runs the guest synchronously.

| Workload | Ordinary keys | Median ms | p95 ms | Median semicolon ms |
|---|---:|---:|---:|---:|
| v1.20 original 100 rerun | 1,020 | 9.63 | 17.12 | 92.42 |
| v1.21 original 100 | 1,020 | 9.33 | 16.86 | 88.14 |
| Backpressure | 1,768 | 8.59 | 12.60 | 78.80 |
| Streaming wc | 1,766 | 14.13 | 32.59 | 144.78 |
| Full-file processing | 1,709 | 11.26 | 22.85 | 128.71 |
| File boundary | 1,689 | 7.70 | 11.41 | 72.83 |
| Twenty maximum-length commands | 2,560 | 10.87 | 28.56 | 80.35 |

The 20 ordinary keys of the requested command had a median of 9.66 ms. Execution at the semicolon took 179.90 ms. Across the backpressure workload, 16 ordinary keys exceeded 20 ms. These are single runs and subject to machine load.

[Keystrokes](evidence/pressure-keys.csv) · [Unix results](evidence/unix-results.csv) · [Pipeline references](evidence/pipeline.json) · [Paired timings](evidence/comparison.csv) · [Stress results](evidence/stress.json)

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
    ./benchmark baseline
    ./benchmark backpressure
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    ./with-font /usr/bin/python3 test_capacity.py pipeline
    ./with-font /usr/bin/python3 test_capacity.py pressure
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
