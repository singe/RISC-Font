# RISC Font Editor 14 — what reaches the guest?

**Partial result.** Typing a previously unseen echo-to-wc expression produces one execution glyph and the expected counts. Only the short-input experiment and legacy exact matches preserve all argument bytes. The longer-input experiment intentionally loses information.

## Reproduce

From the source root on a disposable Linux desktop with Python 3, Qt5, Pillow and system FreeType (Debian packages python3-pyqt5 and python3-pil):

    /usr/bin/python3 experiments/editor/try_qt.py

This launcher loads just the TTF in a stock QPlainTextEdit and requests full hinting. There is no input handler, shaping callback, axis setter or CPU in the launcher. Type one line at a time, lowercase command names, no Enter required:

    $echo AZ | wc;
    $echo something completely new | wc;
    $echo two   words | wc;

Expect 1 1 3, 1 3 25 and 1 2 12 respectively. The shell appends a newline. Use exactly one separator space after echo and before the pipe, then one space followed by wc and a semicolon. Extra argument spaces count, including leading and trailing spaces. Input is 1–32 printable ASCII characters excluding ; | < > & and the dollar sign. Quotes are data. Avoid styling, wrapping or tokenisation within the command. The uppercase bitmap display does not change the underlying text. Backspace removes the terminator. Each output occupies a 32-cell advance. A renderer may cache it, so each keystroke need not re-run the guest.

The recording shows simulated typing in the stock QGIS rich-text editor widget, rendered offscreen with process-local Fontconfig settings. Only Qt5 and QGIS editor widgets were tested. Other editors require rlig across spaces and full native TrueType hinting. A blank result suggests missing hinting. A literal command suggests missing shaping or an unsupported trigger. Avoid installing this research font system-wide.

## Two experiments in one font

1. **Exact component input.** A glyph child sets an invisible contour point to an ASCII byte. A composite parent uses GC[0] to read the hinted Y coordinates, escapes the input and launches the compiled shell once. The original echo and wc execute in the same guest. The font predefines the component membership and order for all 89 singles and 7,921 pairs. This is finite selection, not dynamic glyph assembly. The earlier fixed catalog takes precedence for its exact matches (including HI). Three-byte enumeration would already need 704,969 triples.
2. **Count equivalence.** For other 3–32 byte phrases, contextual GSUB validates prefix and suffix, tokenises spaces and non-spaces, then folds them into (length, word count, previous character class). The last space belongs to the delimiter. One of 300 execution glyphs supplies a quoted representative string with the same length and word count. The same RISC-V guest runs echo and wc once. No output digits are pre-rendered. GSUB has already computed the key statistics. This deliberately cannot preserve spelling, order or whitespace positions.
3. **Controls.** The inherited plain echo mode is still per character, and the optional experiments/editor/bridge.py transport still uses external axes. Neither is used by the new wc demo. No state is retained between lines. The original demo.html is v1.0.

## Validation

Run from the unpacked root. The build and probe scripts use Python with fontTools and Pillow. Pixel tests use system PyQt5 and a light 1x offscreen theme.

    python3 font/build_font.py --editor
    ./experiments/editor/with-font /usr/bin/python3 experiments/editor/test_wc.py
    python3 experiments/editor/probe_composite.py experiments/editor/RISC-Font-v1.4.ttf
    python3 experiments/editor/probe_payload.py
    ./experiments/editor/with-font /usr/bin/python3 experiments/editor/check_qt.py
    /usr/bin/python3 experiments/editor/check_bridge.py

The shaping audit intentionally disables hinting for glyph-ID enumeration. Pixel tests enable it. The payload probe changes only a temporary font, replacing the guest pipeline's wc with cat to reveal the difference between actual and representative input. The bitmap display folds case. The tests compare visible output and read component coordinates; they do not trace every guest memory write. See verification.txt and diagnostics.txt. The fixed catalog JSON omits the new generated rules; those are in experiments/editor/wc_rules.py.

The original archive offered `v1.4.patch` and `v1.0-to-v1.4.patch` for different starting revisions. Those distribution files are absent from this repository. To reproduce the release from Git, run `git worktree add --detach ../risc-editor-14 v1.4` from the repository root. See [editor provenance](../../docs/EDITOR-HISTORY.md).
