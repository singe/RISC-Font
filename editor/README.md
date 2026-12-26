# RISC Font Editor 13 | Track A

The question is whether one guest can receive a never-before-seen argument from plain editor text. v1.3 separates two different results. The normal font produces arbitrary bounded echo by composing independent guest executions. Passing the complete string to one execution still requires assistance.

## Try both on Linux

From the unpacked repository root, with Debian/Ubuntu python3-pyqt5, python3-pil and system FreeType installed:

    /usr/bin/python3 editor/try_qt.py

This opens an unmodified QPlainTextEdit with the font loaded for the current process and native full hinting requested. It has no command handler. Type a fresh variation of the following, on one line:

    $echo coffee at 09:17!;

The closing semicolon should change the visible line to COFFEE AT 09:17! Backspace restores the typed command. Source stays in the document. The dot alphabet shows both cases as capitals. Input syntax is case sensitive. Only use the research font in a test session. To experiment with another Linux application, launch a fresh process with editor/with-font and choose RISC Font Editor 13 at 30 pt. It needs native hinting, required ligatures and shaping across spaces. Broken shaping leaves the trigger visible. Missing hinting can produce a blank. Only offscreen Qt5 and QGIS editor widgets were tested.

    /usr/bin/python3 editor/bridge.py

This separate assisted tool uses the same TTF. Enter the same command and switch on the wc checkbox. Expect 1 3 17 (one line, three words, 16 bytes plus newline). The app shapes the command using QTextLayout, obtains glyph names via FreeType, checks for the start/end markers and recovers their enclosed byte values. It quotes the string for the shell, optionally appends a pipe to wc and packs the command into 64 variation axes. Loading U+E000 once runs the full guest command. The image comes from the actual glyph raster. No host word counting is used outside tests.

## Input and architecture

The streaming syntax accepts 1–32 printable ASCII characters excluding ; | < > & and the dollar sign. Quotes are ordinary data. Semicolon ends the match. Use one trigger per line; substrings in larger runs may also match. Keep editor wrapping and syntax highlighting off. At the current limit, command length and uniform shaping matter, especially on narrow views. This is not Unicode input or a general shell parser.

* Existing exact command rules run first. There are 482 fixed spellings for 258 transcripts. Six earlier plain echo literals now use streaming. The old catalogued echo pipelines remain exact matches and do not use the assisted decoder. See RISC-Font-v1.3.json. Standalone commands do not share state.
* For other eligible echo strings GSUB checks the complete pattern, hides the delimiters and replaces each argument byte with one of 89 result glyphs. No whole-string enumeration. Each glyph launches a quoted one-byte echo through the shared RV32I shell and paints just the first cell. A cached glyph may be reused. No single invocation sees the whole string here. A new pipe such as $echo random phrase | wc; will not work with the font alone.
* The assisted receiver uses GETVARIATION only on its own dedicated glyph. No variation coordinates need to be supplied for ordinary editor echo. The auxiliary axes are a one-way input channel, not shared mutable glyph storage.
* The editor guest budget is 8,192 instructions per execution because some 32-byte wc pipelines reached the old 4,096 limit. The original v1.0 harness and FreeType limits are unchanged.
* probe_storage.py builds a disposable A/B test. On FreeType 2.13.3 a storage write read back as 777 inside glyph A, but a subsequent B on the same face read zero. This rules out that transport on the tested renderer, not every conceivable technique.

## Reproduction

Use Python with fontTools and Pillow for building and reference/probe tests, and system Python with PyQt5 and Pillow for the editor checks. Run from repository root:

    python3 build_font.py --editor
    python3 editor/reference.py
    ./editor/with-font /usr/bin/python3 editor/check_qt.py
    /usr/bin/python3 editor/check_bridge.py
    python3 editor/probe_storage.py

Qt pixel tests assume a light 1x offscreen platform. The bridge tests compare shaped bytes, guest echo pixels and independent wc predictions, including punctuation, repeated spaces and length 32. See verification.txt. The recording uses timed QGIS editor captures and simulated keys, not the bridge. The document and final screenshot are included. For a clean v1.2 checkout, apply v1.3.patch with git am. For a clean reconstructed v1.0 main checkout use v1.0-to-v1.3.patch instead. The ZIP already contains the patched source; root demo.html remains the original v1.0 harness.
