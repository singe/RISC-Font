# RISC-Font v1.31 — Extended Memory

Open [the offline demo](demo.html) and choose **Run job** twice. The font builds a 1,524-byte file on the first run. Watch the cache counters below the pipeline controls. The first job loads two programs. The second hits both. Choose **Number lines** and run again to replace paste with nl while keeping cut.

## Where the code lives

The RV32I scheduler resolves the command names and stores a one-based program ID for each compiled C stage. A reserved EBREAK yields after binding the pipeline. The TrueType interpreter handles that yield at a particular PC. It compares each request with the stage's tag and posts misses into three twilight points. An ordinary exit still ends the command.

FreeType hints a composite's components before its parent. We exploit that ordering. The existing continuation glyphs cycle through three unencoded library components. Each contains the full set of predecoded programs, with immediate pointers already adjusted for one stage. The selected component copies one image into TrueType storage on a miss. Its parent saves the image and tag in twilight points before the next glyph load. The scheduler waits for all requested stages before it resumes the guest.

This is software-managed overlay loading at job boundaries. The font cannot ask FreeType to load an arbitrary glyph by ID. The shape sequence visits libraries in a fixed order. A hit avoids reloading a program from the library. Active records still have to move from twilight points back to volatile storage on each subsequent slice. The three windows are indexed by pipeline position. Moving an identical program to another position can need another load.

| Resource | v1.30 | v1.31 |
|---|---:|---:|
| Glyph IDs used | 31,475 | 31,478 |
| Spare IDs | 34,060 | 34,057 |
| Resident executable bytes | 33,300 | 25,280 |
| Banked C code, counting each binary once | 0 | 8,112 |
| Resident decoder cells used | 33,106 | 26,931 |
| Cells reserved for overlays | 0 | 3,600 |
| Additional resident bytes assuming all distinct instructions | 88 | 1,560 |
| Remaining resident address range in bytes | 408 | 8,428 |
| Font bytes | 3,723,780 | 3,792,836 |

Three windows start at guest instruction addresses 0xc000, 0xc320 and 0xc640. Fetch checks the installed image length. Each window takes 1,200 storage cells for 200 six-cell RV32I records. This permits up to 800 bytes per stage and 2,400 bytes active. The largest current image is cut at 788 bytes. Data accesses continue using the separate guest data mapping. See [catalogue](banks.json) and [resident pool](pool.json).

The experiment trades file size and submission time for capacity. The code is duplicated in the three loaders, and their unused branches still cost interpreter work. More commands consume resident lookup code. Each loader uses 26,364 bytes and has a 65,535-byte glyph instruction limit. Programs larger than a window would need splitting, or a different design. The next scaling experiment is to partition the catalogue into more components and measure how many additional continuation visits that costs.

## Reproduce the cache experiment

Run `python3 test_banks.py`. It reads the final glyph's outline points 7–12 for active count, misses, evictions and three IDs. It compares rendered rows against independently encoded data. A negative control removes the first loader from a temporary copy and checks that a cold request fails. [Raw trace](evidence/banks.json).

| Job on the same face | Hits | Loads | Evictions | Slices |
|---|---:|---:|---:|---:|
| `cut -d: -f2 f\|paste -sd,\|base64` | 0 | 3 | 0 | 14 |
| Repeat | 3 | 0 | 0 | 12 |
| Replace paste with xargs | 2 | 1 | 1 | 14 |
| `printf abc\|base64\|base64` | 1 | 2 | 2 | 3 |
| Original job | 1 | 2 | 2 | 13 |

For an additional program, copy [mask.c](examples/mask.c) into tasks, then run compile_tasks.py and build.py. The SDK test does this in a disposable directory. The 232-byte program fits alongside all 21 released C programs. It adds 68 bytes of resident registry code. The registry, cache and scheduler run inside the font. The browser reads counters after execution.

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

Use a small input for expanding filters. Newline converters are filters and leave the original file alone. Use xxd to inspect nonprinting characters. The earlier [cut](../toolchain/README.md) and [12 scheduler commands](../redirect/README.md) remain available, giving 33 names on this pipeline path. Classic shell commands such as sort, sed and uniq retain their separate parser and buffering limits.

## Capacity and failure modes

The font contains the command registry, guest programs, emulator, scheduler, pipes and files. The HTML uses the same font in FreeType WASM and draws the resulting outlines. There is no utility implementation in JavaScript.

Each interstage link now counts bytes in addition to tracking its live 64- or 128-byte buffer. The guest discards writes that exceed the 1,524-byte total and lets the producer finish. Earlier chunks can still reach the next stage. The shell prints ERR and returns status 1 after overflow. Treat any output as partial. For example, `unix2dos f | wc;` on the full sample adds 16 bytes and exceeds that limit. The original file remains intact. Redirection has its own capacity check and can report REDIR FULL.

A job gets up to 27 slices. Resident code gets up to 2,560 instructions per slice. After the bank gate the quota drops to 1,792 to leave FreeType enough time to restore the mapped records. Full-file encoding and very narrow folds may exhaust the instruction or display budget. The editor accepts 128 characters per command, 101 slots, 48 result rows per command and 176 rows of history. Each started group of 29 characters consumes a slot.

## Performance

The [three file runs](evidence/repeat.md) use identical keystrokes and record the first run in the demo. Host scheduling varies. The single paired comparison cannot establish a speedup from banking.

See [native Qt timings](evidence/timings.md), [per-key CSV](evidence/comparison.csv) and [file checkpoints](evidence/utilities.json). Baseline and release use the same 100 commands. The separate 28-command workload creates the full file and exercises old and new C stages. Ordinary typing excludes the semicolon that executes each job. The numbers are offscreen Qt key delivery and event processing times.

The standard checks cover 100 commands with 173 rows, 44 Linux comparisons and 296 mixed pipelines. The extra 79 cases compare statuses, replay and redirected file bytes, using host utilities where available and explicit expected bytes for other cases. A temporary diagnostic copy reads file records via a spare glyph after the unmodified release runs. Additional checks cover overflow and recovery on both links, 34 cut cases and 70 host cut comparisons.
## Build

Run inside the extended directory of the full repository on Linux. Use Python 3.12. The first command installs a pinned Clang distribution. If a different zig is already on PATH, set RVCC to 'python3 -m ziglang cc' to select the Python package.

    python3 -m pip install ziglang==0.13.0 fonttools pillow
    python3 compile_tasks.py
    python3 build.py
    python3 page.py

The generated files are Extended131.ttf and demo.html. The page reads the checked-in evidence. Rerun the benchmarks below to measure a local build. Font and HTML generation use shared sources in the parent repository.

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
    python3 test_banks.py
    python3 test_sdk.py
    python3 test_toolchain.py
    python3 test_utilities.py
    python3 test_overflow.py
    ./benchmark baseline
    ./benchmark extended100
    ./with-font /usr/bin/python3 test_capacity.py cut
    for i in 2 3; do RUN_SUFFIX=-$i ./with-font /usr/bin/python3 test_capacity.py cut; done
    python3 repeat_report.py
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.

For a separate live check, install Playwright for Python and set CHROMIUM to a local Chromium executable before running python3 test_browser.py.
