# RISC Font v1.5 — passing spelling through to grep

Open **RISC-Font-v1.5.html** locally in a modern WebAssembly browser. No server or font installation is needed. Type a line and end it with a semicolon.

| Input | Raw guest stdout |
|---|---|
| `$echo abc def \| grep bc;` | `abc def\n` |
| $echo acb def \| grep bc; | empty |
| $echo something completely new \| grep completely; | something completely new followed by LF |
| $echo something completely new \| grep Completely; | empty |

## Scope

This is a separate experimental path. The TTF stores a WebAssembly module in its
[HarfBuzz Wasm table](https://github.com/harfbuzz/harfbuzz/blob/main/docs/wasm-shaper.md).
The module sees the entire shaping buffer before it becomes glyph IDs. The
previous TrueType hint interpreter path in ../editor still has its original
limits. Stock editor support for this new path is unverified. A normal renderer
without the optional backend just draws the input. Keep this test font local.

The HTML and Node hosts read the table themselves and supply four ABI functions
for copying, returning and freeing the buffer and looking up advances. They
also inspect RAM after shaping. Neither computes the pipeline. Native HarfBuzz
may impose different metering, memory or run segmentation constraints.
The HTML page renders returned glyph IDs via their ASCII cmap. The inherited
pixel outlines display uppercase, while the data remains case sensitive.

## What runs

* One complete left-to-right run starting with $echo and a space and ending
  with a semicolon. The module copies up to 128 printable ASCII bytes between
  the delimiters, verbatim, into fresh guest RAM at 0x5400. Syntax characters
  still have their normal guest shell meanings. No arbitrary binary or Unicode.
* One call to the bounded RV32I interpreter per accepted run, starting at PC 0
  with the original rom.bin. The compiled shell.c built-ins perform echo,
  piping and literal case-sensitive grep. There is no regex engine. The guest
  sees the full command, including the pattern. No per-character RV calls.
* UART stores at 0x5c00 append bytes. The module removes one final newline for
  display and maps empty output to one blank advance. Other multiline or
  expanding output can fall back. Diagnostics expose exact bytes, boot count
  and steps. Repeated layout may cause repeated calls.
* The CPU targets the trusted bundled ROM and these pipelines. It implements
  the integer instructions used here and UART output, with a 50,000-step cap,
  32 KiB guest memory and 256 output bytes. No checkpoint bus, host files or
  host shell access. No validation of arbitrary third-party modules.

## Reproduce from repository root

Use Python 3 with fontTools, Node.js 18+ and a C compiler. The checked-in ROM
is sufficient. The independent native oracle is used only by tests.

    python3 shaper/build.py
    python3 shaper/page.py
    cc -O2 reference.c -o /tmp/risc-font-reference
    node shaper/test.js /tmp/risc-font-reference
    python3 shaper/native.py

The last probe requires libharfbuzz with the wasm shaper. Exit 77 means
unavailable. It forces that backend and checks the returned glyphs for a
match and miss. Here only graphite2, ot and fallback were available.

Tests compare input memory, guest boots, stdout, display and exact step count
against the native oracle or original input. They include 100 fresh random
strings with both positive and negative patterns, six fallback controls and
an in-memory copy with its first RV instruction replaced by EBREAK. That copy
must halt in one instruction with empty output. See results.txt.
