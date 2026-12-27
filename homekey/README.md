# RISC Font v1.14.1 · Home Key

[Offline demo](demo.html) · [TrueType font](HomeKey114.ttf) · [Starter document](Prompts.txt) · [Guest reference](../ledger/README.md)

Type the following as one uninterrupted sequence, including the final semicolon.

    write a hello;cat a;write a world;cat a;

The prompt stays at the top. world appears under the most recent read. The earlier read still shows hello farther down. Each command keeps its output in normal reading order. No navigation, manual pins, inserted line breaks or repeated dollar signs are required.

## Case-sensitive filenames

v1.14.1 preserves letter case in draft input, history and guest output. The original version drew lowercase letters using uppercase bitmaps. The guest has always treated `baz` and `BAZ` as different names. Try `echo foo bar > baz;echo baz quux >> baz;ls;cat baz;` to verify both lines. If only `baz` exists, `cat BAZ;` returns ERR.

![Qt showing two case-distinct files](evidence/filenames.png)

## Try the native editor

On Linux with Fontconfig, native FreeType hinting and PyQt5, run from the repository root

    homekey/with-font /usr/bin/python3 homekey/try_qt.py

The wrapper supplies a temporary Fontconfig configuration. The launcher opens a standard QPlainTextEdit at 40 px with full hinting, WrapAnywhere and the tested 884 px window width. It loads the starter paragraph and puts the caret after the first marker once. There are no event handlers or runtime cursor adjustments.

1. Type `echo hi;` and continue immediately with `run fib 8;`.
2. Try `echo one > f;echo two >> f;cat f;ls;` without pausing to navigate.
3. Correct a draft using Backspace before the terminator. Do not cross back into a completed command. Use the mouse wheel for scrollback and type again without clicking in the transcript.
4. Start a fresh process for a new session. Use this version's starter document. Ordinary Return and hard newlines break the single shaping run.

## The native caret, one keystroke apart

After four output lines and a correction to the next draft

![Caret after echo next](evidence/draft.png)

Immediately after the semicolon

![Caret at the top and completed command below](evidence/ready.png)

## How it works

The editor stores one input stream between U+E000 and U+E001. The remaining 176 markers U+E002…U+E0B1 provide display rows. The editor still advances its logical insertion index on every keystroke. OpenType substitution changes the width of the preceding text when the semicolon arrives, so the next insertion appears beside the original prompt. The font never sets the editor's cursor position.

- Before completion, each ASCII character occupies 24 px. A contextual padding glyph shrinks to keep the prompt row at 836 px. The final command lookup skips the unfinished draft using the GDEF ligature class and IgnoreLigatures flag.
- On completion, GSUB turns every character into three zero-advance writers. Radices 5, 5 and 4 cover 100 values using 14 alternative writers per column. This saves 18,000 glyph IDs across 100 commands of 30 columns compared with two decimal digits. A zero-advance reader at the semicolon checks the ordinal and length, reconstructs the input and runs the RV32I guest. Completed readers can replay without another guest commit.
- The guest checkpoint, input records and a 256-row circular transcript live in twilight points. The command appends its output in reverse row order, then its heading. Reading backwards gives newest-first groups with each answer upright and in order. Each printed line occupies 16 packed byte pairs.
- Each command ordinal selects a new set of 176 row glyphs. Their only job is to read a row and draw its dots. Even a completely blank or previously cached row gets a fresh glyph identity after a command. The full font uses 63,473 glyphs.

The fixed input position changes the reading order from [Carbon Copy](../carboncopy/README.md). This trades a conventional downward-moving prompt for uninterrupted typing. The editor still sees the original commands and display markers. Copying rendered output as plain text is outside this prototype.

## Browser harness

Open demo.html locally with WebAssembly enabled. Select **Try two writes**, **View source** and **Replay**. The page applies the embedded font's GSUB and GDEF rules to the paragraph, passes new writers and readers to FreeType WASM and draws the independent row outlines. JavaScript provides the input field, previews the caret, scales the canvas and offers Enter as an extra shortcut. The native caret measurements come from Qt. Saving text preserves command input without the guest checkpoint.

## Limits

- Up to 100 commands in one session, 1–30 printable ASCII characters each, excluding the terminator. Type a fresh command directly after each semicolon. There is no escape for a literal semicolon. Stop at 100 in Qt. The HTML disables further input at the limit.
- The guest retains the virtual filesystem, 8,192-instruction limit and four 32-character output rows per command. The latest 176 transcript rows can be viewed, excluding the separate prompt. Older output can roll off.
- Zoom, line wrapping, text segmentation, caches and hinting differ between renderers. Linux Qt5 offscreen and FreeType 2.13.3 were tested. Other environments are unverified. Reopening saved text cannot reliably restore guest state. Never depend on a font instance for durable or isolated storage.
- Each keystroke can reshape the entire paragraph. Late commands are noticeably slower in the test harness. Keep the prescribed size and width. If the source becomes invalid, the native view can stop updating without an error message.

## Rebuild and verify

Use Python 3.10+, fontTools, Pillow, the Qt dependencies above and Node 20+ in this directory.

    python3 build.py
    python3 test_native.py
    ./with-font /usr/bin/python3 test_qt.py
    ./with-font /usr/bin/python3 test_qt.py continuous
    ./with-font /usr/bin/python3 test_qt.py filenames
    ./with-font /usr/bin/python3 test_qt.py insert
    ./with-font /usr/bin/python3 test_qt.py keys
    python3 page.py
    node test_page.cjs

The continuous test types through a four-line answer, corrects a draft and captures the native caret before and after completion. The [current Qt regression](evidence/insert.csv) inserts one command at a time. The filename test types the reported transcript and follow-up checks key by key. The [original v1.14 keyboard test](evidence/keys-v1.14.csv) asserts the cursor rectangle after every key, the underlying text, the recent viewport and the final 173 rows. Direct FreeType tests cover reverse replay, incomplete writers, conflicts and a 484-row run beyond ring capacity. The Node test uses DOM and canvas stand-ins, checks every command group and the final display IDs against Qt, and compares 15,680 pixel sites in the [editor capture](evidence/editor.png). Live browser layout was not visually verified.
