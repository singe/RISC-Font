# RISC Font v1.13 · Carbon Copy

[Offline demo](demo.html) · [Font](CarbonCopy113.ttf) · [New prompt sheet](Prompts.txt) · [Guest commands](../ledger/README.md)

Each output row paints itself automatically. The command glyph draws only the heading. The command and its reply can scroll apart without a standalone semicolon on any output line.

## Run the experiment

Open demo.html, select **Try two writes** and **Scroll past command**. WORLD should remain visible. **View source** shows the numbered markers and the stop characters. Neither HELLO nor WORLD was inserted on the output lines. Only the four commands contain semicolons. **Replay** reloads the row glyphs and the historical command glyphs in reverse order.

For a native test on Linux with Fontconfig, FreeType and PyQt5, run from the repository root

    carboncopy/with-font /usr/bin/python3 carboncopy/try_qt.py

The launcher uses a stock QPlainTextEdit. It selects the font, full native hinting, 40 px, WrapAnywhere and an 884 px window width, opens the sheet and places the caret beside the first dot. There are no keystroke, scroll or paint handlers. The wrapper enables the font for one process. Use a fresh process for each session.

| Type | Move to next empty dot |
|---|---|
| `write a hello;` | Right twice |
| `cat a;` | HELLO takes a row. Press Right four times |
| `write a world;` | Right twice |
| `cat a;` | Scroll down to leave WORLD at the top |

After the semicolon the caret is at the right margin. Two Right presses advance one visual line across a stop and a prompt. Skip all printed rows before typing again. Do not press Return or insert pins. Input is case sensitive and output uses capitals.

![Unmodified Qt widget](evidence/editor.png)

## Why this works

Fine Print put a hard newline between prompts. In Qt each paragraph shapes separately. An unchanged paragraph provides no context from which GSUB could infer that the previous paragraph gained a command.

Carbon Copy preprints a **single paragraph** containing 100 pairs. Each pair has one U+E000…U+E063 prompt and a U+E064 stop. Padding contracts as the user types. At 40 px the advances add up to 836 px per pair, keeping the visual rows aligned. Soft wrapping allows Qt to shape across those rows. Use the new Prompts.txt exactly as provided. Hard breaks, different widths, zoom or a renderer that divides shaping runs differently can break this assumption.

GSUB cannot inspect guest state. It selects four possible output glyphs up front, using the command's terminating stop and the following untouched markers. Each candidate has a unique ID determined by its physical row and distance from the command. A new, closer command therefore selects a different cached glyph for the same address. The four substitutions run from farthest to nearest. Only the TrueType interpreter knows which rows the RV32I guest actually printed. It assigns each occupied row an owner and 16 packed pairs of bytes. Unused candidates remain blank. TrueType function 52 reads a single row without executing the guest.

The command still has a zero-width diagnostic copy of the UART points so tests can compare the output outlines with the guest result. All four diagnostic components have zero horizontal area. This matters because Qt can redraw a whole wrapped paragraph even when its first line is offscreen.

### What we measured

[Glyph trace](evidence/banks.csv) for unchanged row five after three silent commands and one echo

| Most recent command | Glyph ID | Pixels |
|---|---:|---|
| Blank sheet | 64450 | Blank |
| First true | 64354 | Blank |
| Second true | 64254 | Blank |
| Third true | 64154 | Blank |
| echo fresh | 64054 | FRESH |

The keyboard-only control repeats the two-write example in two independent processes. Both versions execute the same guest. The control disables just the four GSUB passes that assign automatic row glyphs. These are actual Qt captures with the command above the viewport.

**Control**

![No automatic glyph](evidence/control.png)

**Carbon Copy**

![Independent WORLD result](evidence/live.png)

The [first session](evidence/sheet0.csv) covers 49 commands and 37 printed rows. The [second](evidence/sheet1.csv) adds two setup writes for log before the remaining 51 original cases and prints 36 rows. The test types each command one key at a time, checks raw document text and pixels, scrolls each output to the top and revisits output in reverse. Additional tests cover four-row output with no following command and 40 isolated redraws. The reverse-scroll phase never adds text.

## Scope

This is a renderer-specific experiment on Linux Qt5 offscreen and FreeType 2.13.3. It uses existing shaping and hinting behaviour. There is no general font mechanism here to invalidate a cache entry in a different paragraph. Each edit can reshape the whole sheet, which gets slower as it fills. Keep the prescribed width and wrap mode. The inherited journal relies on a live renderer instance, in-order editing and shared twilight state. Do not edit committed commands. Reopening saved text does not restore a checkpoint.

The sheet has 100 visual lines, including replies. A command takes 1–30 printable ASCII bytes excluding semicolon, with up to four 32-character rows of guest output. The 8,192-instruction limit and virtual filesystem restrictions from Ledger remain. A guest error or overflow may leave an unusable line. Start a new session if this happens.

The browser demo runs the embedded TTF through FreeType WASM. JavaScript applies the font's extracted GSUB passes to the current command and the next four marker pairs, draws the independent row outlines, handles navigation and verifies them against the diagnostic points. It previews draft text and scales the result. It does not reproduce Qt's wrapping algorithm or glyph cache. Node tests exercise the inline script using DOM and canvas stand-ins and compare 7,140 dot positions with Qt. Browser layout has not been visually checked.

## Rebuild and verify

From this directory use Python 3.10+, fontTools, Pillow, the Qt dependencies above and Node 20+.

    python3 build.py
    python3 test_native.py
    python3 control.py
    ./with-font /usr/bin/python3 test_qt.py banks
    ./with-font /usr/bin/python3 test_qt.py
    ./with-font /usr/bin/python3 test_qt.py 0
    ./with-font /usr/bin/python3 test_qt.py 1
    python3 page.py
    node test_page.cjs
