# Track A v1.2 — commands in an editor

Run from the source root on Linux with Qt5, FreeType and Python 3 (Debian/Ubuntu package python3-pyqt5):

    /usr/bin/python3 editor/try_qt.py

This loads the TTF for the process and opens a stock QPlainTextEdit with full hinting. It has no command handler. Use a wide line, type lowercase command names and preserve spaces and case exactly. The bitmap alphabet displays uppercase even for lowercase source. Backspace after the semicolon reveals your input.

| Type | Expected visible result |
|---|---|
| `$programs;` | FIB WC CALC CP |
| `$fib 8;` or `$run fib 8;` | 0 1 1 2 3 5 8 13 |
| `$fib 8 | wc;` | 1 8 17 |
| `$run calc 7-9;` or `$calc 7-9;` | -2 |
| `$sum 9;` | 45 |
| `$echo HELLO WORLD | wc;` | 1 2 12 |
| `$write f HI;run cp f g;ls;` | F G |
| `$write f HELLO;run wc f;` | 5 BYTES |
| `$run fib 8 > seq;cat seq | wc;` | 1 8 17 |

**Scope:** 488 exact triggers and 264 distinct transcripts. All four ROM programs are exercised. Calculator operands are individual digits, plus or minus. Fibonacci accepts 1–12. Echo has six predefined strings. See RISC-Font-v1.2.json for the exact mappings. Unrecognised text normally stays literal. A matching substring inside a longer string can still trigger. Each command glyph starts fresh, so $ls; alone shows an empty row. The source text remains intact on copy or save. A recognised multi-command transcript shares guest state within its one render. No cross-line state, arbitrary argument transport or upload of new binaries via typing.

## Other applications

For test sessions only. Avoid installing experimental builds system-wide. Use an editor that shapes across spaces, enables OpenType rlig and runs native TrueType hints. For example try `./editor/with-font mousepad --disable-server` and choose **RISC Font Editor 12**, 30 pt. Mousepad itself is unverified. The wrapper scopes Fontconfig settings to the launched process. An already running application may ignore them. With hinting disabled, the matched screen is blank. Broken shaping typically leaves the trigger visible. Allow a 32-cell advance per command.

## What changed

The build-time catalog generator expands a finite grammar into ligature rules. Each distinct ASCII transcript gets a composite glyph referencing the same unlit row. The glyph pushes the reversed input bytes and count and calls one shared TrueType function in fpgm. Its byte writer fills the guest input buffer and terminates it. The shared function resets the VM, executes the original RV32I ROM and paints the first 32 cells. The aliases reuse glyph IDs. GSUB cannot directly pass a captured string to this function. Nothing reads the JSON files at runtime.

The old ten-command font used 260,504 bytes. The same ten inputs with the new architecture used 136,556 bytes. Adding 478 spellings and 254 distinct command payloads produced 163,100 bytes, a 26,544-byte increase. Costs depend on the spelling and shared prefixes. This works for bounded choices but enumerating arbitrary text scales exponentially.

## Extend and verify

Edit commands() in editor/catalog.py. Yield a pair of strings, for example `yield 'answer', 'run calc 6+7'`. The builder adds $ and the final semicolon. Ensure results fit one row. Do not add host-side computation. To add a new ROM application, first update and rebuild the guest using the main project toolchain. Adding a mapping alone cannot add an absent program.

From the root, with fontTools and Pillow installed for the builder and reference:

    python3 build_font.py --editor
    python3 editor/reference.py
    ./editor/with-font /usr/bin/python3 editor/check_qt.py

The reference step uses the original v1.0 transport with the same ROM, independently checking all 200 arithmetic expressions. The editor test uses a light 1x Qt5 offscreen viewport, sends keys and compares visible pixel cells, input text and backspace reversals. It also checks four unsupported inputs and three unhinted controls. expected.json is test data only. The tests cover the two paths through the common guest, not independent CPU implementations.

QGIS.png and document.txt show the final editor view and its underlying text. record_qgis.py uses stock QgsRichTextEditor via python3-qgis with simulated keystrokes and paced capture. Run from a fresh temporary working directory using absolute paths to with-font and record_qgis.py with QT_QPA_PLATFORM=offscreen. No standalone desktop editor was tested.

The ZIP includes v1.2.patch for application with git am on the v1.1 commit. For a v1.0 checkout, use the included v1.0-to-v1.2.patch instead. Use a clean branch. The root demo.html is still the v1.0 harness.
