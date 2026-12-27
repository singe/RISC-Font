# RISC Font v1.15 · Fast Forward

[Offline demo](demo.html) · [TrueType font](FastForward115.ttf) · [Typing sheet](Prompts.txt) · [Import sheet](Import.txt) · [Guest commands](../ledger/README.md)

Fast Forward keeps the fixed input line, case-sensitive display, 100 guest commands and 176 scrollback rows of Home Key. The latency changes live in the TTF. The normal starter document is byte-for-byte identical to v1.14.1.

## Try it

Open demo.html offline with JavaScript and WebAssembly. Type the following without moving the caret.

    write a hello;cat a;write a world;cat a;ls;

The newest result appears first. The fifth command is the first to move an older command out of the active group. **View source** shows that the original text is still there. **Replay** checks recorded commands in reverse without advancing the guest.

On a fresh sheet, **Run 100** submits the test cases sequentially and checks each visible answer. The chart below the editor shows the recorded Linux measurements. Change the selector to compare ordinary keys and semicolons. Browser speed does not change those measurements.

For the native Linux experiment, install PyQt5, Fontconfig and FreeType with native hinting. From the repository root run

    fastforward/with-font /usr/bin/python3 fastforward/try_qt.py

The launcher uses an ordinary QPlainTextEdit with 40 px full hinting, WrapAnywhere, an 884 px window and one initial caret placement. It does not intercept input, cache guest results, rewrite text or move the cursor as you type. Use semicolons, keep completed text intact and avoid Return. Backspace is fine inside an unfinished command.

**Pasting long sequences.** The typing sheet assumes at most four new completed commands between renderer passes. If the editor coalesces more than four commands into one repaint, the guest may miss earlier commands and stop advancing. For long pastes start a fresh session using the full import prompt.

    fastforward/with-font /usr/bin/python3 fastforward/try_qt.py --import

The alternate prompt in Import.txt keeps every command available for shaping and costs more on edits. Both modes use the same font. The HTML automatically uses this path when a single submission includes more than four commands.

## What changed

1. **Bound the work for completed input.** A contextual GSUB pass counts semicolons with at least four subsequent terminators. It skips ordinary body characters for this count. Multiple substitution removes the old bodies and all but the final ordinal from the shaping buffer. The ordinal selects the correct slot for the next writer. The document keeps every source character and the renderer still scans it.
2. **Skip impossible output.** A command can occupy at most five rows. The font leaves the unused tail as empty outlines until enough commands exist to reach it. The same physical markers stay in the document.
3. **Move each character's dots together.** The old row painter interpreted each dot of a 5 × 7 cell separately for every redraw. The build now emits a TrueType function per printable character. Each function lists the two top vertices of each lit dot and moves them together using SLOOP and SHPIX. The same guest executes with the same command budget. Dot positions are tested against the native render.

The first two changes are isolated in commit 6233bb2. The final painter is in b938b65. The intermediate timings are retained to separate their contributions.

## Measured results

Linux Qt 5.15.15, PyQt 5.15.11, FreeType 2.13.3. The same 100 commands passed on each font. All 173 rows and 1,120 caret positions were checked.

| Metric | v1.14.1 | v1.15 | Reduction |
|---|---:|---:|---:|
| Median non-terminator | 187.5 ms | 99.3 ms | 47.0% |
| 95th percentile non-terminator | 386.5 ms | 124.0 ms | 67.9% |
| Median semicolon | 226.3 ms | 123.9 ms | 45.2% |
| Median non-terminator in commands 91–100 | 324.3 ms | 104.4 ms | 67.8% |
| Sum of all event intervals | 233.64 s | 99.71 s | 57.3% |

The intermediate font took 211.7 s of key processing. The larger gain came from batching dot movements in the painter. The final font settles near 100 ms per ordinary key after the first 40 commands. It still has to shape the paragraph and render the transcript.

[Paired key samples](evidence/comparison.csv)

## Benchmark method

Each version runs the same [100 commands](cases.py) in a fresh Qt5 process, one key at a time. The test asserts the caret after each key, the underlying paragraph and recent viewport after every command, then checks all 173 printed rows. The harness never pastes a command in a timing run.

One interval starts immediately before QTest.keyClicks and ends after QApplication.processEvents returns. The test records 1,020 ordinary keys and 100 terminators. Timing excludes assertions, screenshot reads and disk writes. This measures processing in the Linux offscreen Qt event loop. It does not measure physical keyboard, display scanout or browser latency. A single run per build on a shared machine is indicative. A full paragraph and more occupied rows can still make later keystrokes slower.

[Home Key samples](evidence/baseline-keys.csv) · [Intermediate samples](evidence/window-keys.csv) · [Fast Forward samples](evidence/fast-keys.csv) · [Chart data](evidence/timings.json)

## Reproduce

Use Python 3.10+, fontTools, Pillow, PyQt5 for the system interpreter and Node 20+ in this directory.

    python3 build.py
    python3 test_native.py
    ./with-font /usr/bin/python3 test_qt.py
    ./with-font /usr/bin/python3 test_qt.py continuous
    ./with-font /usr/bin/python3 test_qt.py filenames
    ./with-font /usr/bin/python3 test_qt.py import
    ./benchmark baseline
    ./benchmark fast
    python3 report.py
    python3 page.py
    node test_page.cjs

The benchmark replaces its own CSVs. Use labels such as baseline2 and fast2 and run `python3 report.py baseline2 fast2` to compare new samples separately. The intermediate font can be retrieved with `git show 6233bb2:fastforward/FastForward115.ttf > /tmp/window.ttf` and tested with `FASTFORWARD_FONT=/tmp/window.ttf ./benchmark fast-window`.

Direct FreeType tests compare Qt's ordinary and import glyph sequences at each command boundary. They also check replay, incomplete input, conflicting input, case-sensitive file names and a 484-row workload that wraps the 256-row ring. The browser test runs the embedded script under Node with DOM and canvas stand-ins. It verifies the generated font, glyph IDs, transcripts, chart selector and 15,680 sampled Qt dot positions. Live browser layout was not visually verified.

## Limits

One session accepts up to 100 commands, 1–30 printable ASCII characters each excluding the semicolon. Each has up to four 32-character output lines and 8,192 guest instructions. A fresh process is recommended per session. Guest files and transcript state are renderer-local. Saving text does not preserve a guest checkpoint. Reopening a populated typing sheet, changing the font size, breaking the shaping run, or editing old input may leave the display stale. Linux Qt5 offscreen with FreeType 2.13.3 was tested. Other rendering engines may behave differently.
