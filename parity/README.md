# RISC Font v1.7 Parity

This is a font-only error-correction experiment for the Twilight transport. The checked-in TTF uses GSUB, glyf, fpgm and prep. The editor provides normal shaping and native hinting. Only use the font in an isolated test session. It can still show a previous answer.

## Run from the repository root

Use Linux with system Python 3, Qt5 (python3-pyqt5), FreeType and Fontconfig. The wrapper scopes the font and full hinting to the test process. The launcher registers the font in a stock QPlainTextEdit. No input callback interprets commands.

    parity/with-font /usr/bin/python3 parity/try_qt.py

Type one plain unwrapped line at a time with the dollar prefix. The semicolon triggers shaping. For example try the following in order.

    $echo abc def | grep bc;
    $echo acb def | grep bc;
    $echo banana | grep an;
    $echo something completely new | grep completely;

Expect ABC DEF, an empty line, BANANA and SOMETHING COMPLETELY NEW. The source is preserved. Backspace over the semicolon restores it. The font displays capitals. The actual search is literal and case sensitive. Text is 1–24 printable ASCII characters, pattern 1–12, excluding pipe and semicolon from both. Preserve the spaces around the fixed syntax. Timing, line segmentation, caching, native hinting and zone persistence are renderer dependent.

## What the font does

1. GSUB computes a forward selector for eight partitions and a reverse key h over text, the literal pipeline separator and pattern. Each reverse step multiplies by 17, adds the byte and reduces modulo 167. Partition, pattern length and h choose one of 16,032 readers.
2. GSUB compresses the delimiter into one zero-valued position. It distributes this logical byte sequence into 16 stripes by index modulo 16. For each stripe it emits an invisible glyph representing (h + sum of bytes) modulo 127. The key changes the parity glyph identities across commands. A separate seventeenth symbol carries (h + text length) modulo 127. Ordinary text and pattern glyphs still transmit their original bytes.
3. Each partition uses 54 twilight Y coordinates for 24 text bytes, 12 pattern bytes, a length, 16 check symbols and a length mirror. Check symbols are stored one higher to reserve zero. A reader marks consumed data and check slots by adding 256 to the low byte. Fresh writes clear that mark. An absent or marked byte is a potential erasure.
4. The reader uses the fresh length mirror when available. In each stripe with exactly one missing byte and fresh parity, it subtracts h and all known bytes from the check symbol, modulo 127. A stripe with multiple missing writes retains its previous candidates. The full reverse key must still agree. Function 49 marshals the shell-escaped bytes and calls the original v1.4 function 48 once. It sends a diagnostic echo of [STALE] on a failed check. The original RV32I shell performs the pipeline on accepted input.

A cached reader skips validation. A matching finite checksum is not a guarantee of correct input. The check value and key share information. They are intended only for accidental omissions. Other rendering orders, repeated glyph loads without a reader, and eviction can cause additional failures.

## Results

The cases and stress harness are byte-identical to v1.6. Each order runs in its own process with one Qt5 offscreen widget at 40 px and a single dollar prefix. The first 80 commands include 39 in-place substring edits, then 10 additional repeats precede 20 more distinct commands in one document. Forty scroll observations follow. Only the 100 distinct commands are scored. A correct blank counts as a miss. All four runs use the same cases, so these are order checks, not independent datasets.

| Order | v1.6 correct | v1.7 correct | Diagnostic | Other wrong |
|---|---:|---:|---:|---:|
| Fixed | 70 | 98 | 2 | 0 |
| Seed 1 | 65 | 87 | 13 | 0 |
| Seed 2 | 68 | 88 | 12 | 0 |
| Seed 3 | 67 | 92 | 8 | 0 |

Fixed order yielded 58 hits and 40 expected blanks. All 41 whole commands and 39 edits passed. The two rejections occurred on multiline entries 92 and 99. A first-load model indicates multiple affected data positions sharing a stripe. Repeats scored 10/10 and scrolling 36/40. In all four orders the 100 distinct commands selected 100 different readers. A separate control outside the corpus reproduces a silent failure on our stack. Both of the following lines select reader 53383 and display TEST 5 when entered in order.

    $echo test 5 | grep t;
    $echo test 31 | grep t;

The stock widget test reads pixels only. A separate diagnostic copy captures pre-repair cells, NUL-terminated command bytes at 0x5400 and guest halt state using outline points. It replays each shaped glyph ID on its first appearance only, in order of the distinct cases. This models caching, not internal Qt telemetry. In the fixed order it saw 49 intact commands, 49 repaired commands (91 changed data bytes), and two rejections. Across the four replays no accepted command had unexpected bytes. Separate forced omissions cover each of 36 byte positions, 16 simultaneous losses in distinct stripes, a missing length, and two rejection controls. Direct uncached rendering passed all 100 cases using FreeType 2.13.3.

## Reproduce

From the repository root use Python 3.10+ with fontTools and Pillow in addition to the Qt prerequisites. The font is prebuilt. Only run the first command to regenerate it.

    python3 parity/build.py
    parity/run.sh /tmp/fixed.csv
    for seed in 1 2 3; do parity/run.sh "/tmp/order-$seed.csv" "$seed"; done
    python3 parity/compare.py
    python3 parity/cold.py
    python3 parity/trace.py
    parity/with-font /usr/bin/python3 parity/collision.py

compare.py checks the archived results in evidence/ against v1.6. Compare freshly produced files with those archives using diff. The first parity checkpoint a66a74d scored 78. Keyed parity and separator compression in 2903460 reached 97. The separate length mirror raised that to 98. All three versions are preserved in Git.
