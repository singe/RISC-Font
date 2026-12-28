# RISC-Font v1.30 — Utilities

Open [the standalone demo](demo.html) and choose **Run job**. The guest creates f with 16 colour records and fills its 1,524-byte capacity. Select **Number lines** and run again. All of the following work on that file.

    cut -d: -f2 f | paste -sd,;
    cut -d: -f2 f | nl -ba -w1 -s:;
    cut -d: -f2 f | paste -sd, | upper > g;
    wc g;

The first command joins the 16 names into a 95-character line plus LF in 7 of 27 execution slices. The second numbers the lines from 1:AMBER through 16:AZURE in 8 slices. The last two save and count the joined stream. Expect `1 1 96`. In the editor use the semicolon to submit. The demo presets handle it for you.

## Twenty new commands

The syntax below describes the tested subsets. All programs are freestanding C compiled to RV32I. Each source command takes operands directly and must come first. A filter reads a single file as its last operand when first, or stdin when downstream. Add a semicolon to each example.

| Source | Example | Scope |
|---|---|---|
| basename | `basename /a/b.txt` | One path, last component |
| dirname | `dirname /a/b.txt` | One path, parent component |
| expr | `expr length typography` | Length of one nonempty word |
| printf | `printf %s:%s red blue` | Repeated format with %s, %%, escaped backslash, LF and TAB |
| test | `test red != blue` | Single word, !, -n, -z, = and !=. Use status to see the result |

The shell consumes a layer of escapes. Type `printf %s\\n red blue;` to emit two lines. The command uses two literal backslashes before n.

| Filter | Example | Scope |
|---|---|---|
| paste | `paste -sd, f` | Serial join with one delimiter. -s uses TAB |
| nl | `nl -ba -w1 -s: f` | All lines, width 1 and a single-byte separator. Keep the flags in this order |
| xargs | `xargs f` | Default echo on simple whitespace-separated words. Quotes and escapes are rejected. No command invocation |
| fold | `fold -w8 f` | Printable byte columns, default width 80, attached width 1–1524 |
| strings | `strings -4 f` | Printable ASCII and TAB runs, one-digit minimum, default 4 |
| look | `look 00 f` | Case-sensitive literal prefix scan, input order, no dictionary |
| colrm | `colrm 3 8 f` | Remove an inclusive range of printable byte columns. Omit end to remove the rest |
| expand | `expand f` | TAB stops every eight columns |
| unexpand | `unexpand f` | Leading blanks to eight-column TAB stops |
| unix2dos | `unix2dos f` | LF to CRLF, preserve existing CRLF |
| dos2unix | `dos2unix f` | CRLF to LF, preserve lone CR |
| base32 | `printf abc\|base32` | Padded encoding, 76-column lines |
| base64 | `printf abc\|base64` | Padded encoding, 76-column lines |
| xxd | `printf abc\|xxd -p` | Plain lowercase hex, 30 bytes per line |
| od | `printf abc\|od -An -tx1 -v` | Hex bytes without offsets or duplicate suppression |

Use a small input for expanding filters. Newline converters are filters and leave the original file alone. Use xxd to inspect nonprinting characters. The earlier [cut](../toolchain/README.md) and [12 scheduler commands](../redirect/README.md) remain available, giving 33 names on this pipeline path. Classic shell commands such as sort, sed and uniq retain their separate parser and buffering limits.

## Capacity and failure modes

The font contains the command registry, guest programs, emulator, scheduler, pipes and files. The HTML uses the same font in FreeType WASM and draws the resulting outlines. There is no utility implementation in JavaScript.

Each interstage link now counts bytes in addition to tracking its live 64- or 128-byte buffer. The guest discards writes that exceed the 1,524-byte total and lets the producer finish. Earlier chunks can still reach the next stage. The shell prints ERR and returns status 1 after overflow. Treat any output as partial. For example, `unix2dos f | wc;` on the full sample adds 16 bytes and exceeds that limit. The original file remains intact. Redirection has its own capacity check and can report REDIR FULL.

The execution limit is 27 slices of 2,560 guest instructions. Full-file encoding and very narrow folds can exhaust the instruction or display budget. The editor accepts 128 characters per command, 101 slots, 48 result rows per command and 176 rows of history. Each started group of 29 characters consumes a slot. Use a fresh session for a new sample.

| Resource | v1.29.1 | v1.30 |
|---|---:|---:|
| C stages | 1 | 21 |
| Guest executable bytes | 24,188 | 33,300 |
| Distinct decoded instructions | 3,396 | 4,083 |
| Additional bytes assuming unique instructions | 3,744 | 88 |
| Address space remaining in ROM | 9,520 | 408 |
| Glyph IDs used | 31,475 | 31,475 |
| Font bytes | 3,709,416 | 3,723,780 |

The v1.25 instruction pool stores repeated instructions once. The 9,112 new executable bytes include the updated registry and pipe checks. The decoder gained just 687 unique instruction records. [pool.json](pool.json) records the final allocation. A further 232-byte mask utility plus its registry entry exceeded the decoded pool. The SDK test replaces base32 with mask in a temporary build. Twenty is the measured result for this selection of features, not a mathematical maximum.

## Verification

See [native Qt timings](evidence/timings.md), [per-key CSV](evidence/comparison.csv) and [file checkpoints](evidence/utilities.json). Baseline and release use the same 100 commands. The separate 28-command workload creates the full file and exercises old and new C stages. Ordinary typing excludes the semicolon that executes each job. The numbers are offscreen Qt key delivery and event processing times.

The standard checks cover 100 commands with 173 rows, 44 Linux comparisons and 296 mixed pipelines. The extra 79 cases compare statuses, replay and redirected file bytes, using host utilities where available and explicit expected bytes for other cases. A temporary diagnostic copy reads file records via a spare glyph after the unmodified release runs. Additional checks cover overflow and recovery on both links, 34 cut cases and 70 host cut comparisons.
## Build

Run inside the utils directory of the full repository on Linux. Use Python 3.12. The first command installs a pinned Clang distribution. If a different zig is already on PATH, set RVCC to 'python3 -m ziglang cc' to select the Python package.

    python3 -m pip install ziglang==0.13.0 fonttools pillow
    python3 compile_tasks.py
    python3 build.py
    python3 page.py

The generated files are Utilities130.ttf and demo.html. The page reads the checked-in evidence. Rerun the benchmarks below to measure a local build. Font and HTML generation use shared sources in the parent repository.

An equivalent direct invocation for cut, with zig on PATH, is

    zig cc -target riscv32-freestanding -mcpu=generic_rv32 -Oz -mno-relax \
      -ffreestanding -fno-stack-protector -fno-sanitize=all \
      -Wl,-T,stage.ld -Wl,-e,cut -Wl,--gc-sections tasks/cut.c -o cut.elf

The verified driver is zig cc. RVCC also accepts an external Clang or RISC-V GCC driver and RVLIB can specify a matching RV32I/ILP32 runtime archive. These alternative installations are unverified. They must produce self-contained text for the same guest ABI.

## Native editor

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Reproduce

Use Python 3.12, ziglang 0.13.0, GCC, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 compile_tasks.py
    python3 build.py
    python3 test_codec.py
    python3 test_budget.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_timeslice.py
    python3 test_robin.py
    python3 test_common.py
    python3 test_cut.py
    python3 test_sdk.py
    python3 test_toolchain.py
    python3 test_utilities.py
    python3 test_overflow.py
    ./benchmark baseline
    ./benchmark utils100
    ./with-font /usr/bin/python3 test_capacity.py cut
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.

For a separate live check, install Playwright for Python and set CHROMIUM to a local Chromium executable before running python3 test_browser.py.
