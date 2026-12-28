# RISC-Font v1.33 — Virtual Memory

Open [the standalone demo](demo.html) and choose **Run job** twice. Watch catalogue loads fall from three to zero as the font remembers the three pages of the new 1,860-byte C filter. The first command below numbers and lowercases the second column of the full sample file. The second returns **16 16 135**.

    table -n -l 2 f;
    cat f | table -n -l 2 | wc;

In an empty session try `echo blue:green:red > f;table -n -u 1,3 f;` for `1:BLUE:RED`. [table](tasks/table.c) adds numbering (-n), uppercase (-u), lowercase (-l) and trimming (-t) to the fields syntax.

The output is `blue,red`. This is a small project-specific filter. Its syntax is `fields [-s] [-dX] [-oY] LIST [file]`. Select columns 1 to 128 with numbers, comma-separated lists, ranges like 1-3 and open ranges like 2-. Output follows input order, deduplicating overlapping ranges. The input delimiter defaults to a colon. Output uses the input delimiter unless overridden. The -s option skips lines without a delimiter. Downstream stages read stdin.

## Mapping executable code

Every stage has a 5,120-byte virtual code range starting at 0xc000, 0xd400 or 0xe800. Fetches are bounded by the installed image length. The old two-page assumption is gone. The [planner](paging_plan.py) uses dynamic programming to split at instruction boundaries, penalizing branches across pages, especially loops. It also weighs page count, balance and function returns. The resulting pages of table contain 496, 692 and 672 bytes.

The font's prep program initializes a shared 72-cell directory at storage indices 65432–65503. Each program ID points to a zero start offset preceded by the image size and followed by exclusive page ends. The number of pages varies with the binary. Address space, directory capacity, catalogue bytecode and the execution budget all limit what fits. Only code is paged. File size and data memory are unchanged.

Each stage still dispatches from one 800-byte frame of 200 decoded instructions with six storage cells each. Three backing frames per stage live in twilight points. On a page crossing the interpreter retries the same PC once the mapping changes. A midpoint check after seven of fourteen blocks lets a cached page resume within a slice. A late hit waits until the next slice. A miss needs another visit to the catalogue glyph.

The font fills empty frames first. Two recent frame indices identify the least recently used of three for replacement. The cache survives commands on the same face when the renderer retains state. Read the glyph counters in the demo to distinguish page switches from catalogue loads. Loads equal entry misses plus switches minus cached switches.

## What changed on a full file

| Command | v1.32 slices | v1.33 slices |
|---|---:|---:|
| `fields 1-2 f` | 13 | 11 |
| `cat f \| fields -o, 1,2 \| wc` | 18 | 15 |
| `cat f \| lower \| fields 2` | 27 | 24 |
| `fields 1-2 f \| fields 2 \| wc` | 19 | 13 |

Compare [previous traces](../paging/evidence/paging.json) and [current traces](evidence/paging.json) in the same command order. The [VM checks](evidence/vm.json) exercise eviction order, remove page three as a negative control and repeat table. The cold call takes 14 slices with four of six crossings cached. The repeat takes 13 with all six cached. The pipeline through wc takes 19.

[The stress test](test_stride.py) replaces table in a disposable build with 5,080 bytes of compiled C spanning seven pages. It counts input bytes and performs 411 volatile additions. Both runs emit bb through xxd -p. [The trace](evidence/stride.json) shows the cost of a sequential scan larger than the cache. Both traversals miss on every crossing, with four evictions then seven. The shipped font contains 23 compiled commands totalling 11,044 bytes. It leaves 34,058 glyph identifiers free.

[Repeated measurements](evidence/repeat.md) cover the unchanged 28-command workload. The separate paged run includes four table commands after filling f. The 20 ms target applies to median ordinary typing.

## Compiled commands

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

Use a small input for expanding filters. Newline converters are filters and leave the original file alone. Use xxd to inspect nonprinting characters. The earlier [cut](../toolchain/README.md) and [12 scheduler commands](../redirect/README.md) remain available, giving 35 names on this pipeline path. Classic shell commands such as sort, sed and uniq retain their separate parser and buffering limits.

## Capacity and failure modes

The font contains the command registry, guest programs, emulator, scheduler, pipes and files. The HTML uses the same font in FreeType WASM and draws the resulting outlines. There is no utility implementation in JavaScript.

Each interstage link now counts bytes in addition to tracking its live 64- or 128-byte buffer. The guest discards writes that exceed the 1,524-byte total and lets the producer finish. Earlier chunks can still reach the next stage. The shell prints ERR and returns status 1 after overflow. Treat any output as partial. For example, `unix2dos f | wc;` on the full sample adds 16 bytes and exceeds that limit. The original file remains intact. Redirection has its own capacity check and can report REDIR FULL.

A job gets up to 27 slices. Resident code gets up to 2,560 instructions per slice. After the bank gate the quota drops to 1,792 to leave FreeType enough time to restore the mapped records. Full-file encoding and very narrow folds may exhaust the instruction or display budget. The editor accepts 128 characters per command, 101 slots, 48 result rows per command and 176 rows of history. Each started group of 29 characters consumes a slot.

## Performance

Host scheduling varies. The same-machine comparison is descriptive and does not isolate a single cause.

See [native Qt timings](evidence/timings.md), [per-key CSV](evidence/comparison.csv) and [file checkpoints](evidence/utilities.json). Baseline and release use the same 100 commands. The separate 28-command workload creates the full file and exercises old and new C stages. Ordinary typing excludes the semicolon that executes each job. The numbers are offscreen Qt key delivery and event processing times.

The standard checks cover 100 commands with 173 rows, 44 Linux comparisons and 296 mixed pipelines. The extra 79 cases compare statuses, replay and redirected file bytes, using host utilities where available and explicit expected bytes for other cases. A temporary diagnostic copy reads file records via a spare glyph after the unmodified release runs. Additional checks cover overflow and recovery on both links, 34 cut cases and 70 host cut comparisons.

## Build

Run inside the vm directory of the full repository on Linux. Use Python 3.12. The first command installs a pinned Clang distribution. If a different zig is already on PATH, set RVCC to 'python3 -m ziglang cc' to select the Python package.

    python3 -m pip install ziglang==0.13.0 fonttools pillow
    python3 compile_tasks.py
    python3 build.py
    python3 page.py

The generated files are VM133.ttf and demo.html. The page reads the checked-in evidence. Rerun the benchmarks below to measure a local build. Font and HTML generation use shared sources in the parent repository.

An equivalent direct invocation for cut, with zig on PATH, is

    zig cc -target riscv32-freestanding -mcpu=generic_rv32 -Oz -mno-relax \
      -ffreestanding -fno-jump-tables -fno-stack-protector -fno-sanitize=all \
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
    python3 test_banks.py
    python3 test_paging.py
    python3 test_vm.py
    python3 test_stride.py
    python3 test_fields.py
    python3 test_sdk.py
    python3 test_toolchain.py
    python3 test_utilities.py
    python3 test_overflow.py
    ./benchmark baseline
    ./benchmark vm100
    ./with-font /usr/bin/python3 test_capacity.py cut
    for i in 2 3; do RUN_SUFFIX=-$i ./with-font /usr/bin/python3 test_capacity.py cut; done
    ./with-font /usr/bin/python3 test_capacity.py paged
    python3 repeat_report.py
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.

For a separate live check, install Playwright for Python and set CHROMIUM to a local Chromium executable before running python3 test_browser.py.
