# RISC Font v1.5 Twilight

A separate branch from the original v1.4 editor font. This build targets one pipeline. It carries the same v1.4 guest ROM and RV32I interpreter in prep and fpgm. There is no Wasm, variation axis transport, plugin, callback or shell code in the editor. The v1.4 experiments remain under editor/.

## Run on Linux

On a Debian desktop with Python 3, Fontconfig, FreeType and python3-pyqt5, from the repository root run

    sh twilight/with-font /usr/bin/python3 twilight/try_qt.py

The launcher registers the font for this process, requests full hinting and opens a stock QPlainTextEdit. It does not intercept typing. The font has its own family name, RISC Font Twilight. Avoid installing it globally. Use a fresh process for each set of four lines. Type each line as a single unstyled run. The semicolon is the trigger. Enter simply starts another line.

    $echo banana | grep an;
    #echo acb def | grep bc;
    @echo abc def | grep bc;
    %echo something completely new | grep completely;

Expect BANANA, a blank line, ABC DEF and SOMETHING COMPLETELY NEW. Backspace removes the semicolon and reveals the source. The document retains the typed characters. Copying retrieves the command. The inherited bitmap alphabet displays capitals but matching is case sensitive.

Each prefix selects a separate set of glyph IDs. **Use each prefix once per process.** Qt can reuse old writer and reader glyphs even after a line has been deleted. For a changed command use an unused prefix before typing the terminator, or restart the application. Reusing the prefix can silently display a previous answer.

## Scope and limits

Use exactly one space between syntax tokens. Text accepts 1–24 characters, pattern 1–12. Both support printable ASCII except the pipe and semicolon. Spaces, quotes, dollar signs and backslashes are literal data. The guest performs a case-sensitive substring search. No regular expressions. A miss emits no bytes. An unsupported renderer or a failed render can also appear blank, so start with a known match.

These are shaping bounds. Long expensive combinations can exceed renderer limits. In the tested stack, 23 dollar signs followed by b searched for 11 dollar signs followed by b produced a blank despite a match. A diagnostic load returned FreeType 0x8b. Shorten the input on a new prefix. Persistence of zone 0, rendering order and caching vary by renderer. Only Qt5 offscreen with native full hinting and system FreeType 2.13.3 was tested. Other editors may break the run into pieces.

## Data path

1. Required ligatures validate a complete suffix and prefix. Contextual substitutions assign the text and pattern characters to position-specific glyphs. The trigger syntax selects the pipeline. No GSUB rule tests whether a character matches the pattern.
2. Zero-advance glyphs write character codes into twilight Y coordinates 0–23 and 24–35 with SCFS. A separator glyph writes the text length to point 36. The pattern length selects a final execution glyph. Real collinear outlines allow the tested hinter to process the writers without drawing ink.
3. The execution glyph reads points with GC[0] and shell-escapes the arguments for literal transport. It calls v1.4 function 48 once, which writes the NUL-terminated command at guest address 0x5400, resets the CPU and runs echo and grep in one boot. Each execution of that glyph has one launch. Editors can independently rerender or skip glyphs.
4. Guest UART output drives the hinted row. No host parser, external data or precomputed grep output is used.

## Rebuild and verify

Use Python 3 with fontTools and Pillow plus system PyQt5. Run from the repository root.

    python3 twilight/build.py
    sh twilight/with-font /usr/bin/python3 twilight/check.py
    python3 twilight/trace.py

The first test types commands and checks actual pixels, unchanged source, deletion and malformed syntax. It also reports the stale-cache control. The separate trace test obtains glyph IDs from Qt and replays them in order using FreeType. A temporary diagnostic copy exports guest RAM and stop state via outline points after the guest returns. It checks every allowed character, mixed case, spacing, and both boundaries. This trace is separate from the stock widget tests. See results.txt. The optional record.py drives the same widget with simulated typing and writes PNG frames in the current directory.

The ZIP contains the complete source tree and a single patch against the v1.4 checkout. To use that patch in an existing v1.4 checkout run git am with the supplied patch. The standalone extracted tree already includes the changes.
