# RISC Font v1.12 · Fine Print

[Interactive demo](demo.html) · [TrueType font](FinePrint112.ttf) · [Blank UTF-8 sheet](Prompts.txt) · [Shell reference](../ledger/README.md)

Each command takes one physical line plus zero to four printed lines. The next free dot is the next prompt. The eight commands below fit in 13 lines. Paper Trail needed 40.

![Unmodified Qt text widget at 40 px](evidence/editor.png)

## Try scrolling in the HTML

Open demo.html offline. Choose **Try two writes**, then **Scroll past command**. WORLD vanishes when its command leaves the viewport. Choose **Pin output** without scrolling back. WORLD should reappear. **View source** shows the two standalone semicolons on lines 3 and 6. **Replay** checks the old answers in reverse. Run **cat a** and the live file should still contain WORLD.

The page applies the embedded font's GSUB rules and loads actual hinted outlines through embedded FreeType WASM. JavaScript previews typing, advances to the next unused prompt, models viewport clipping and can enter all pins in one click. It compares each pin with the corresponding command output. The browser models line visibility and does not reproduce Qt's glyph cache. **Save typed text** preserves the prompts, commands and pins. **New sheet** starts a fresh guest.

## Try the TTF in Linux Qt

Use Python 3 with PyQt5, Fontconfig and FreeType native hinting. From the repository root run

    fineprint/with-font /usr/bin/python3 fineprint/try_qt.py

This opens a regular QPlainTextEdit with the font and sheet selected, full hinting at 40 px, wrapping off and no input or rendering hooks. The wrapper provides a temporary Fontconfig configuration. For another compatible editor select RISC Font Fine Print, open Prompts.txt and place the cursor after the first dot. Other editors and renderers are unverified.

1. Type `write a hello;` on line 1. The semicolon completes the command. A successful write is silent.
2. Use Down and End to reach the dot on line 2. Type `cat a;`. HELLO occupies line 3.
3. To pin HELLO, move down to line 3, press End and type only `;`. The letters are drawn by the font. The underlying line held just one Unicode character.
4. On line 4 type `write a world;`. On line 5 type `cat a;`. Pin line 6 the same way. Scroll the commands offscreen to check the independent rows.

Skip pinning to test automatic redraw by the following completed command. Enter commands in order. Avoid Return, extra blank lines, editing committed rows and pinning an unused prompt. A premature pin may cache a blank result. Use one fresh process per sheet.

## How the rows work

The sheet supplies 100 different Unicode characters from U+E000 through U+E063. The font cannot insert newlines or ask the editor to change individual line heights. Each prompt advances one line. A completed command uses GSUB writers and the RV32I guest from Ledger. The font scans the 32 × 4 UART display for the last non-space, nonzero cell, retaining any internal blank lines. It advances the journal by one plus that height. A result that would run off the sheet is rejected before committing guest state.

Each occupied output address has 17 twilight points holding an owner ID and 16 pairs of bytes. The command paints its own heading and output. Two additional paths use read-only TrueType function 52.

- A completed heading includes up to four zero-advance glyphs that draw upwards. They compare row ownership with the preceding physical line. This restores the previous result if its command has scrolled away and the following heading is still in view.
- A dot followed immediately by a semicolon selects a separate 4,480-point glyph on that physical line. It reads only its row. Each pin works even if neither neighbouring command is visible. Neither path runs the guest.

![Scrolled Qt viewport with the two output lines above ls](evidence/scrolled.png)

Blank prompts may already have cached glyphs before any output exists. Without a pin or visible neighbour, an offscreen command cannot repaint them. The last command is the easiest way to reproduce this. Pins are optional and manual in a native editor. In a long sheet pin each output row for reliable clipping behaviour in the tested renderer.

## Limits and tests

One sheet has 100 physical lines, including output. Each command takes 1–30 printable ASCII bytes excluding semicolons. Input is case sensitive, display uppercase. Output clips after four rows. The 8,192-instruction budget and guest file limits still apply. The virtual filesystem and journal depend on the lifetime of the FreeType size and interpreter state. Zooming, resizing the font, reopening a saved document or sharing a face between views may lose or mix state. A rejected command may display !! and be cached. Restart with a clean sheet if necessary.

Rebuild from this directory with Python 3.10+, fontTools, Pillow, the Qt dependencies above and Node 20+.

    python3 build.py
    python3 test_native.py
    ./with-font /usr/bin/python3 test_qt.py
    ./with-font /usr/bin/python3 test_qt.py 0
    ./with-font /usr/bin/python3 test_qt.py 1
    python3 page.py
    node test_page.cjs

Linux Qt5 offscreen and FreeType 2.13.3 passed the original 100 cases on [sheet one](evidence/qt0.csv) and [sheet two](evidence/qt1.csv). The second session adds two setup writes for log. The sessions used 86 and 89 lines respectively. The tests check raw text, guest responses, headings, 73 pins, reverse scrolling, a four-row result, a negative control and 40 isolated redraws in a viewport shorter than one line. Native FreeType additionally checks reverse replay, conflicts and last-line overflow. Node runs the page script with DOM and canvas stand-ins, checks Qt glyph IDs and compares 7,140 dot positions against the first six Qt lines. Browser layout was not visually tested.
