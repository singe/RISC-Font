# RISC-Font v1.27 — Redirect

In [the offline demo](demo.html), choose **Run job**, then **Count g** and **Read g**. The first click populates f with 16 lines (1,524 bytes) and runs the first command below. The other buttons submit ordinary commands to the same font.

    cat f | lower | grep hello > g;
    wc g;
    cat g;

The first match crosses a 64-byte read. The last one ends immediately before the final newline. The result is three lines spanning nine display rows. The count is `3 3 276`. Choose **Append to g** and run again to obtain `6 6 552`. The demo sends text to the renderer and reads glyph outlines. The RISC-V guest inside the TrueType font parses the commands, executes the tasks, and owns the files. These files live in the font session. Resetting the sheet discards them.

![Native Qt after reading g](evidence/common.png)

## Commands to try

| Command | Effect on the demo file |
|---|---|
| cat f \| grep V \| cat > g | Save both matching lines, 180 bytes |
| tail -n 2 f \| tr V v \| wc | Count the last two lines after transliteration, 2 2 180 |
| tac f \| head -n 3 \| rev > g | Take the last three lines in reverse order and reverse their characters |
| rev f \| rev \| cat > g | Reproduce all 1,524 input bytes |
| pump f \| lower \| tally > g | Store the text 1524 158433 followed by LF |
| lower < f \| grep hello >> g | Append matching lines to g |

## Guest implementation

The cooperative scheduler accepts one to three stages. The shell validates every stage before opening its output file. The final task gets a file write callback in place of the display callback. It copies spans straight to the destination record. Pipe capacities remain 128 and 64 bytes for a three-stage job and 64 bytes for two stages.

Output may replace or append to one file. A failed append restores the starting length. An overflowing overwrite leaves a truncated file. Both report REDIR FULL and status 1. The cooperative path rejects an input/output alias before truncation. Keep filenames distinct on the classic path as well. Internal pipes and the 2 KiB of private workspace per task never consume guest file slots.

The new rev, tac, tail and tr utilities and the new head adapter share a routine in tools.S. They drain their input into private workspace before producing output. Even head -n 0 drains the pipe so the producer can retire. This bounds memory for the current file limit. It also means these five routines require space proportional to the maximum input. Grep still matches incrementally.

Each command has up to 27 slices of 2,560 RV32I instructions. Shorter slices keep long memory-copy loops within FreeType's per-glyph execution limit. The default demo uses 18 slices. The font contains 65,506 glyphs. Its remaining decoded ROM capacity is estimated at 4,336 additional bytes if every new instruction requires a unique record.

## Scope

The twelve stage names are cat, pump, lower, upper, grep, wc, tally, head, tail, rev, tac and tr. Use a single filename on the first stage or redirect input with <. The shell requires a semicolon to submit a command. Use printable ASCII, one literal word for grep, one character each for the source and replacement in tr, and an optional -n count from 0 through 128 for head and tail. Counts default to ten. The wc output uses compact spacing.

Classic-only commands retain their legacy path except for compatible redirected pipelines. Classic switches, sort, sed and uniq still have their own syntax and buffering limits. Some classic connections stop at 128 bytes. Arbitrary Unix binaries, unlimited pipelines and every possible combination of options are outside this implementation. A job can exhaust its instruction budget. The display has 48 rows per command and 176 scrollback rows. The sheet has 101 slots, one per started block of 29 command characters.

## Verification

The original 100-command regression, 44 Linux reference comparisons, 296 mixed pipelines and 168 compiled jobs passed. The redirection tests cover 24 file checkpoints, including missing matches, invalid arguments, overwrite, append overflow and replay. The release font checks rendered results and status. A second run with an unused glyph instrumented for readback compares guest file lengths and bytes against reference data. The diagnostic font is temporary. The pair tests cover all 144 ordered pairs on a short input and repeat the matrix on the full fixture with default head and tail counts.

| Qt event workload | Ordinary keys | Median ms | p95 ms | Above 20 ms |
|---|---:|---:|---:|---:|
| v1.26 regression | 1,020 | 7.17 | 14.27 | 20 |
| v1.27 regression | 1,020 | 5.15 | 7.55 | 2 |
| v1.27 file setup and mixed jobs | 1,880 | 7.72 | 18.24 | 41 |
| Target command alone | 30 | 9.36 | 11.35 | 0 |

The slowest target key took 11.37 ms. The semicolon took 308 ms including guest execution. Measurements are single Qt offscreen runs with other tests running, excluding physical display refresh. Load varies between runs. The evidence directory includes raw event timings and comparison results.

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
    python3 test_redirect.py
    python3 test_pairs.py
    python3 test_full_pairs.py
    ./benchmark baseline
    ./benchmark redirect100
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
