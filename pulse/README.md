# RISC Font v1.9 Pulse

[Open the standalone Pulse test page](demo.html) in a browser. Press **Run**, then **Replay glyphs**, then **Read**. The final read should still show 08. Use **New session** to create a fresh FreeType face. The page can run locally without a server.

The web harness embeds the exact TTF, its two active substitution lookups serialized by fontTools and the pinned FreeType WASM from web/. The build adds three exports to that module without changing its code. A small JS shaper applies the extracted ligature and context mappings. FreeType loads glyphs explicitly, so this tests the guest and its journal independently of native editor caching. The canvas displays the 5×7 dots from the hinted outlines. Rebuild with `python3 pulse/page.py` from the repository root and test with `node pulse/test_page.cjs` using Node 20 or later. The Node test uses DOM stand-ins and checks all 100 outputs against Qt.

Pulse is an execution freshness experiment. It reuses the RISC Font RV32I interpreter with a dedicated 84-byte counter guest. Use Witness separately for echo and grep. Pulse has no filesystem or general shell.

## Try it

Use Linux, Fontconfig, native TrueType hinting, system Python 3 and python3-pyqt5. Start a fresh process from the repository root.

    pulse/with-font /usr/bin/python3 pulse/try_qt.py

Type continuously on one line, with no spaces or Return. Wait for each answer before typing the next command. Keep appending. The stock QPlainTextEdit has no command handler. The wrapper scopes the font and hinting settings to the child process.

    $get;$inc;$get;$add7;$get;

![Qt viewport showing 00 01 01 08 08](evidence/mixed.png)

The first read sees zero. The identical second read sees one. Values are hexadecimal and wrap after FF. Try the following in a fresh process.

    $get;$add7;$get;$inc;$get;

![Qt viewport showing 00 07 07 08 08](evidence/alternate.png)

Both runs select the same third reader. Its output changes with the preceding guest write. This rules out simply printing the ordinal.

## Why the extra context matters

A ligature lookup maps each command to an operation. A left-to-right contextual lookup uses the preceding command glyph to assign one of 100 consecutive positions. Each operation and position has its own glyph ID. The user types identical commands, while the renderer sees different cache keys. The first position repeats if you clear the line or start another line. The font has no event source for distinguishing identical input in identical shaping context.

The guest gets only the delta in x10. It loads a byte at 0x4800, adds the delta, masks to eight bits, stores it and emits two hexadecimal characters through UART at 0x5c00. The program is assembled in build.py and loaded at 0x2800. The original interpreter dynamically decodes the instructions. The position never enters the arithmetic.

TrueType function 49 restores the byte from twilight point 0. Point 1 is the next position. Each later point records an operation and its input byte. A successful new command commits the guest byte and advances the position. If the renderer loads an old glyph again, the guest recomputes its answer from its original input without committing. A bitmap cache hit can also show that historical answer without running any instructions. A conflict, out-of-order load, overflow or guest failure displays !! when the reader runs.

These are first-render semantics. A repaint can execute code, and a cache hit can skip it. The journal limits repeated effects while the same twilight state survives. It does not provide durable storage, session isolation or a general exactly-once guarantee. Other documents could share a font instance. Size changes, eviction, layout boundaries, renderer choices and disabled hinting can break the experiment. Use a separate test process. No edits, line breaks or arbitrary pastes are supported. Restart the test process to start a new history.

## Verification

Run from the repository root. Building requires Python 3 and fontTools. The direct FreeType tests also import Pillow. The prebuilt font is included.

    python3 pulse/build.py
    pulse/run.sh

The suite first creates a temporary unguarded control. On this Qt5 stack the control displayed 00 02 02 for one increment. The guarded font displayed 00 01 01. The control outcome can vary by renderer. Test scripts type text and sample pixels. They never write the counter or supply answers to the editor.

| Test | Observed |
|---|---|
| 100 consecutive increments | 100 correct, final 64 hex |
| 100 mixed operations | 100 correct, final F5 hex |
| 100 additions of seven | 100 correct, final BC hex |
| 900 px viewport with horizontal scrolling | 100 correct increments |
| 99 increments loaded three times each, then backwards via FreeType 2.13.3 | Final read 63 hex |
| Clear and repeat the initial read after incrementing | Old 00, demonstrating the boundary |
| Conflicting operation at a committed position | !! |

The per-command CSV files include prior-cell and repaint checks. The first three runs also check that positions 101 and 102 display !!. These are focused state tests, separate from the v1.8 pipeline corpus.
