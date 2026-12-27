# RISC Font v1.17 · BusyType

[Offline editor](demo.html) · [TrueType font](BusyType117.ttf) · [Typing sheet](Prompts.txt) · [Import sheet](Import.txt) · [Linux comparisons](evidence/unix-results.csv)

## Try it

Open the downloaded HTML and select **Count fruit**. The example writes a file called fruit in the guest filesystem. It replaces any existing guest file with that name. The equivalent input is

    echo pear > fruit;
    echo pear >> fruit;
    echo apple >> fruit;
    echo pear >> fruit;
    sort fruit|uniq -c|sort -nr;

Type continuously without Return. You should see three pears and one apple, with the most frequent item first. Next try

    sort -u fruit;
    grep -n pear fruit;
    sed s/pear/plum/ fruit;
    echo banana | grep -o an;

Use **New sheet** before each suite. **Run 100** exercises the original shell. **Run Unix 44** checks recorded Linux expectations including exit status. **Fill 176 rows** checks the whole scrollback. The web page applies the font's substitutions and uses FreeType WASM for guest execution. Canvas reconstructs the display from the font's hinted points. The draft and caret are previews. No utility is implemented in JavaScript.

On Linux with PyQt5 and FreeType, from this directory run

    ./with-font /usr/bin/python3 try_qt.py

The ordinary Qt text widget uses 40 px full native hinting, kerning and WrapAnywhere at 884 px. Keep the document in one paragraph. The semicolon commits the command. Use the preset caret position, avoid editing old commands and start a fresh process for a new session. Paste at most four commands at once or start with the full replay sheet using the --import option. The page selects the import prompt for longer submissions.

## Commands

All four commands are always available. Supply one filename or use stdin by omitting it or passing a dash. Switches can be grouped or separated and a double dash ends option parsing.

| Command | Supported behaviour |
|---|---|
| sort | Byte order, -r reverse, -n signed decimal integer prefixes, -u unique keys |
| uniq | Adjacent duplicates, -c counts, -d repeated groups only |
| grep | Literal matches, -i ASCII folding, -v invert, -c matching line count, -n line numbers, -o non-overlapping matches |
| sed | Literal s/old/new/ for first occurrence per line, s/old/new/g for all, /text/d for deletion |

Patterns are nonempty single tokens. No regex syntax, sed escaping, alternative delimiters, address ranges, locale rules or general Unix quoting. Sort and uniq have space for 16 input lines. Numeric comparison supports up to nine digits per compared prefix. Files and pipes hold 128 bytes each. Use short lines and small datasets. Resource-heavy commands may exhaust FreeType's instruction limit before the guest reaches its 8,192 instruction ceiling. Reset the sheet if a command cannot commit. This is a research subset. Error diagnostics and edge cases such as missing final newlines can differ from GNU tools.

The editor supports 100 commands of 1–30 printable ASCII characters, up to three pipeline stages, four output rows of 32 cells per command, and 176 scrollback rows. Text alone does not preserve guest memory. Other renderers or hinting settings can change the results.

## Inside the font

[filters.S](filters.S) contains the shared option parser, file and pipe selection, line scanner, insertion sort and output routines. [firmware.py](firmware.py) assembles its small RV32I dialect and links it at 0x7800 against the checked-in firmware. It validates the base ROM digest and original dispatch instruction. The guest dispatches four exact command names before resuming the original shell switch for other commands. The resident extension uses 1,940 bytes and leaves all three dynamically loaded RFX4 slots free. The linker is specific to this ROM revision. Rebuilding the base with a different compiler requires checking the symbol addresses and calling convention.

The optional compact mode in the font builder derives the two high operand addresses at execution time, reducing each decoded instruction from eight storage slots to six. The editor font checkpoints file headers and occupied data blocks, skips empty jobs and restores installed images by size. Image data is saved when a load attachment is present. This reduces interpreter work on ordinary commands. The original v1.16 text encoding, glyph selection and tile positioning are unchanged.

## Tests and reproduction

Run in this directory with Python 3.10+, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU utilities and Node 20+. No cross-compiler is needed with the pinned ROM. Benchmark commands replace the local evidence files.

    python3 build.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py unix
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames import full distinct; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    ./benchmark baseline
    ./benchmark busy
    python3 report.py
    python3 page.py
    node test_page.cjs

[unix.py](unix.py) runs fixed reference commands under LC_ALL=C. Twelve setup commands plus 44 command/status pairs make a separate 100-step session. The Qt test reads pixels after each command and scrolls through the retained tail of 234 transcript rows. It compares displayed lines and final-stage exit status. It cannot distinguish terminal whitespace or compare stderr byte for byte. The Node test exercises the embedded page with DOM and canvas stand-ins.

The [paired run](evidence/comparison.csv) measured Qt key delivery and event processing for 1,120 identical keys per font on Linux offscreen. It excludes physical display latency. Ordinary key medians were 7.015 ms for v1.16 and 6.574 ms for v1.17. Semicolon medians were 47.855 and 44.977 ms. See [detailed timings](evidence/timings.json). Timing varies with machine load.
