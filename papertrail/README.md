# RISC Font v1.11 Paper Trail

[Interactive HTML](demo.html) · [TrueType font](PaperTrail111.ttf) · [UTF-8 prompt sheet](Prompts.txt) · [Qt results](evidence/qt.csv)

Paper Trail preserves the typed command above four rows of guest output. A single Unicode character starts each line. Every prompt displays as a dollar sign but identifies a different journal position. The 100 characters span U+E000 through U+E063. Other fonts may show boxes or unrelated symbols.

## Try the standalone page

Save demo.html and open it in a browser with JavaScript and WebAssembly. No server or external downloads are required. **Try two writes** runs four commands. **Replay** loads those glyphs in reverse order. Follow with **cat a** to check that the live file still contains WORLD. **New sheet** drops the renderer session.

Type a command in the input field and finish with a semicolon. The page also accepts Enter or Run. **View source** shows the code points and original spelling. **Save typed text** includes all 100 Unicode prompts and the submitted commands, without a guest checkpoint. **Copy commands** copies the commands in Ledger's ASCII syntax. Use **Blank prompts** to start a new document in a native editor.

## Try the font in Qt

On Linux with Fontconfig, native FreeType hinting and python3-pyqt5, run the following from the repository root.

    papertrail/with-font /usr/bin/python3 papertrail/try_qt.py

The launcher loads Prompts.txt into a stock QPlainTextEdit, positions the caret after the first prompt and selects 40 px full hinting with wrapping disabled. It installs no command handlers. The wrapper makes the font available in this process only.

1. Type `write a hello;` after the first prompt. The command remains visible. A successful write prints nothing.
2. Press Down, then End. Type `cat a;` to display HELLO below the command.
3. Press Down, then End. Type `write a world;`.
4. Press Down, then End. Type `cat a;` again. This line should show WORLD. The earlier read should still show HELLO.

![Four commands in the actual Qt widget](evidence/editor.png)

Use one command per existing line. The dollar sign is already there. Return would insert an unaddressed line. The semicolon completes the shaping pattern. It remains in the underlying text and is omitted from the rendered heading. The 5 × 7 glyphs show capitals, while the document and guest retain case. Incomplete text sits on the same baseline as the final heading. Each line reserves five rows even if the output is empty.

## What runs where

The shell, virtual files, command transport, guest applications and output journal are inherited from [Ledger](../ledger/README.md). For example try `echo hello | grep ell;`, `run fib 8;`, `ls;`, `load args;` and `args one two;`. Use `status;` for the last exit code. Use short, printable ASCII command bodies of 1–30 bytes, excluding semicolons. Input is case sensitive.

GSUB substitutes a completed Unicode prompt into the head for its slot. Digit writers transfer the input bytes to twilight points. The TrueType reader commits a new command or replays the saved UART bytes. It then paints the original command from that slot's saved input. This preserves the command even if the guest tokenizes its own copy or produces no output. The 32-column heading uses two columns for the prompt and space. The four UART rows remain available. The page and the native font both use the same TTF.

The web harness emulates an editor's display. It previews incomplete text with the same dot alphabet, applies extracted GSUB lookups to each completed line, explicitly loads the resulting glyphs in an embedded FreeType WASM face, then paints all five rows from their hinted outlines. It advances the prompt automatically. Native editors may cache, split or reorder glyphs differently.

## Limits

Use a fresh renderer session and fill the prompts in order. Do not skip, reorder or edit committed lines. An out-of-order render can leave a cached rejection. Reopening a completed sheet does not reliably restore state. A cached reader can bypass validation. The journal lives only as long as the relevant font instance and can be shared across views. Use a separate process for each session. The guest operates on virtual files only. A failed execution may display !!. The 8,192-instruction limit, 32 × 4 output clipping and shell limits from Ledger still apply. Native testing used Linux Qt5 offscreen and FreeType 2.13.3. Compatibility with other renderers is unverified.

## Rebuild and verify

From papertrail/ use Python 3 with fontTools and Pillow, the Qt packages above and Node 20 or newer.

    python3 build.py
    python3 test_native.py
    ./with-font /usr/bin/python3 test_qt.py
    ./with-font /usr/bin/python3 capture.py
    python3 page.py
    node test_page.cjs

The Qt test types all 100 bodies using Down and End between prompts, checks document contents, reads heading and output pixels before and after repaint and revisits all 100 lines in reverse. The native test additionally forces replay with and without writers, then checks the live files. The Node test runs the inline web code with DOM and canvas stand-ins. It compares the 100 Qt glyph sequences, guest outputs and headings, and checks all 22,400 dot sites in the four-command screenshot against the canvas drawing calls. This checks the rendering data independently of browser layout, which has not been visually verified.
