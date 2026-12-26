# Track A v1.1 | A shell command as a required ligature

In a disposable Linux test session, select **RISC Font Editor**, 30 pt (40 px at 96 dpi), with full native TrueType hinting. Use plain text, a wide line and no syntax highlighting. Type the lowercase characters below, including the dollar sign, spaces and semicolon. Do not press Enter.

    $run fib 8;

Expected display:

    0 1 1 2 3 5 8 13

The font's normal bitmap alphabet looks uppercase even for lowercase input. The input is case sensitive. Backspace after the semicolon restores the command. The document and clipboard retain the original source. A rendered result is not an edit to the file.

## Try it locally

From the unpacked source root, with Debian/Ubuntu Python 3 and python3-pyqt5 installed:

    /usr/bin/python3 editor/try_qt.py

This opens an empty QPlainTextEdit with full native hinting requested and the font loaded in this process only. No command handler, input conversion or VM is in the launcher. For another Linux editor, try:

    ./editor/with-font mousepad --disable-server

Then select the font in the editor. This second command is an unverified compatibility experiment. The wrapper uses a temporary Fontconfig configuration for one process. Some editors override hinting, split words into separate shaping runs, suppress substitutions, or use an existing process. Avoid system-wide installation of research builds.

## What was tested

    ./editor/with-font /usr/bin/python3 editor/check_qt.py

The headless test sends Qt key events to an unmodified QPlainTextEdit, samples pixels from the viewport, compares each answer against an independent Fibonacci sequence, checks unchanged source, backspaces, and checks the hinting-off blank control. Use a light theme at 1x scale. QGIS.png shows the stock QgsRichTextEditor with the contents of document.txt. record_qgis.py uses Qt key events and widget captures, with deliberately paced frames, and requires python3-qgis. Run it in a temporary directory using absolute paths to with-font and record_qgis.py with QT_QPA_PLATFORM=offscreen. No standalone desktop editor was verified.

## Build and design

    python3 build_font.py --editor

Run from the repository root with fontTools. This uses the shipped ROM and manifest. The original v1.0 build and browser demo remain separate. The new TTF has no variation axes. A required GSUB ligature selects one of ten one-line glyphs for literal commands with n from 1 through 10. Input is fixed per glyph. Its TrueType program clears the guest environment, injects the ASCII command and invokes the original bounded RV32I interpreter and ROM, including shell.c and apps/fib.c. The same pixel painter draws the first screen row. An unhinted output glyph has zero-area contours. If text remains unchanged, check shaping. If the result is blank, check native hinting. Each substitution takes a 32-cell advance. Cached glyphs can be reused. There is no arbitrary argument transport or persistent session here.
