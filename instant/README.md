# RISC Font v1.16 · Instant Replay

[Offline demo](demo.html) · [TrueType font](InstantReplay116.ttf) · [Typing sheet](Prompts.txt) · [Import sheet](Import.txt) · [Guest commands](../ledger/README.md)

Instant Replay keeps the same starter text, 100-command limit, four-command input window and 176 scrollback rows as v1.15. The speedup lives in the font. Leave kerning on because the font uses contextual positioning to align overlapping tiles.

## Try it

Open demo.html offline with JavaScript and WebAssembly. Type the following without moving the caret.

    write a hello;cat a;write a world;cat a;ls;

The newest result appears first. The fifth command is the first to move an older command out of the active group. **View source** shows that the original text is still there. **Replay** checks recorded commands in reverse without advancing the guest.

On a fresh sheet, **Run 100** submits the test cases sequentially and checks each visible answer. **Fill 176 rows** on a fresh sheet runs 100 numbered echo commands in one import and checks each retained row. The chart below the editor shows the recorded Linux measurements. Change the selector to compare ordinary keys and semicolons. Browser speed does not change those measurements.

For the native Linux experiment, install PyQt5, Fontconfig and FreeType with native hinting. From the repository root run

    instant/with-font /usr/bin/python3 instant/try_qt.py

The launcher uses an ordinary QPlainTextEdit with 40 px full hinting, WrapAnywhere, an 884 px window and one initial caret placement. It does not intercept input, cache guest results, rewrite text or move the cursor as you type. Use semicolons, keep completed text intact and avoid Return. Backspace is fine inside an unfinished command.

**Pasting long sequences.** The typing sheet assumes at most four new completed commands between renderer passes. If the editor coalesces more than four commands into one repaint, the guest may miss earlier commands and stop advancing. For long pastes start a fresh session using the full import prompt.

    instant/with-font /usr/bin/python3 instant/try_qt.py --import

The alternate prompt in Import.txt keeps every command available for shaping and costs more on edits. Both modes use the same font. The HTML automatically uses this path when a single submission includes more than four commands.

## What changed

A single v1.15 output glyph spans 32 cells. At 40 ppem its advance is 836 pixels. Qt 5's [FreeType font engine](https://codebrowser.dev/qt5/qtbase/src/platformsupport/fontdatabases/freetype/qfontengine_ft.cpp.html#909) declines to cache metrics for glyphs wider or taller than 255 pixels or with a linear advance above 32767 in 26.6 units. Repeated layout therefore makes a wide glyph expensive even if its text has stayed the same.

1. Repack the same 4,480 outline points as eight columns by four rows. Each tile advances 192 pixels. Four tiles plus a 68-pixel spacer preserve the original line width. The display function reads four strips of packed characters from the guest journal. It clears unused strips at the end of a partial band.
2. Give each command ordinal its own tile IDs. Ordinary draft keys reuse the current IDs. A semicolon selects the next bank so Qt gets fresh outlines. The guest, command budget and journal format stay the same.
3. Handle clipping. The first prototype drew the band from its first line alone. Scrolling past that line made the top of the viewport blank. Now GSUB expands each of the four markers into an anchor, the same four tiles and a spacer. Contextual positioning in the kern feature raises the repeated tiles by zero, one, two or three lines. Even one visible line can paint the band. This trades extra glyph references and overlapping ink for reusable metrics and single-line scrolling.

The web page shapes the same IDs and reads tile outlines through embedded FreeType. It assembles the four strips directly in canvas. The native test exercises Qt's actual GPOS, wrapping, caching, caret and scrolling.

## Measured results

One paired run on Linux, Qt 5 offscreen, 40 px, full hinting, 884 × 571, FreeType 2.13.3. Same 100 commands, 1,120 key events, 173 transcript rows, and matching caret checks for both fonts. Timing includes Qt key delivery and event processing. Pixel assertions and screen capture happen outside the timer. These are local event times and exclude physical display latency.

| Milliseconds | v1.15 | v1.16 |
|---|---:|---:|
| Ordinary key median | 97.614 | 6.184 |
| Ordinary key p95 | 123.349 | 11.329 |
| Ordinary key median, commands 91–100 | 112.081 | 10.206 |
| Semicolon median | 122.898 | 43.634 |
| All keys median | 98.130 | 6.559 |

[Paired key events](evidence/comparison.csv) · [Summary by ten commands](evidence/timings.json)

Two additional v1.16 checks cover all 176 rows. A 484-line import wraps the 256-row ring. A second run types 100 unique echo commands and reads back every retained row at successive scrollbar positions. After command 88 filled the display, the [remaining ordinary keys](evidence/distinct-keys.csv) had a 9.887 ms median.

## Reproduce

Use Python 3.10+, fontTools, Pillow, PyQt5 for the system interpreter and Node 20+ in this directory.

    python3 build.py
    python3 test_native.py
    ./with-font /usr/bin/python3 test_qt.py
    ./with-font /usr/bin/python3 test_qt.py continuous
    ./with-font /usr/bin/python3 test_qt.py filenames
    ./with-font /usr/bin/python3 test_qt.py import
    ./with-font /usr/bin/python3 test_qt.py full
    ./with-font /usr/bin/python3 test_qt.py distinct
    ./benchmark baseline
    ./benchmark instant
    python3 report.py
    python3 page.py
    node test_page.cjs

The benchmark replaces its own CSVs. Use labels such as baseline2 and instant2 and run `python3 report.py baseline2 instant2` to compare new samples separately.

Direct FreeType tests compare Qt's ordinary and import glyph sequences at each command boundary. They also check replay, incomplete input, conflicting input, case-sensitive file names and a 484-row workload that wraps the 256-row ring. The browser test runs the embedded script under Node with DOM and canvas stand-ins. It verifies the generated font, glyph IDs, transcripts, chart selector and 15,680 sampled Qt dot positions. Live browser layout was not visually verified.

## Limits

One session accepts up to 100 commands, 1–30 printable ASCII characters each excluding the semicolon. Each has up to four 32-character output lines and 8,192 guest instructions. A fresh process is recommended per session. Guest files and transcript state are renderer-local. Saving text does not preserve a guest checkpoint. Reopening a populated typing sheet, changing the font size, breaking the shaping run, or editing old input may leave the display stale. Linux Qt5 offscreen with FreeType 2.13.3 was tested. Other rendering engines may behave differently.
