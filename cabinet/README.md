# RISC-Font v1.34 — Filing Cabinet

Open [the standalone demo](demo.html). Choose **Read the last five bytes** to exercise an 8 KiB file, or **Fill all 32 files** to occupy every block. Delete x29 to free 2,112 bytes. Enter `cp a x29;df;` to allocate them again. Choose **New sheet** before switching datasets. The volume lives in a renderer session. Saving the source preserves typed commands, with no independent disk image.

## Try it by hand

    echo tail > src;
    truncate big 8187;
    append src big;
    stat big;
    dd big last 8187 5;
    cat last;
    df;
    fsck;

Expected highlights include `big 8192 43`, `tail`, and `OK`. To process a slice of a larger file, extract it with dd and pass that small file into a pipeline.

## Commands

Use one space between arguments. Names are case-sensitive single tokens of one to seven printable characters. Stay with letters and digits for compatibility with shell syntax. The directory is flat. Each operation below is a standalone command, with a semicolon to submit it. The short forms intentionally implement a subset of Unix semantics.

| Command | Behaviour |
|---|---|
| df | Total, allocated and available bytes |
| ls -l, stat f | Name, logical bytes and allocated blocks |
| du f | Allocated bytes rounded up to 192-byte blocks |
| touch f | Create an empty file or leave an existing file intact |
| truncate f 8192 | Create or resize, zeroing newly exposed bytes |
| cp f g | Independent copy, replacing g |
| mv f g | Rename without overwriting an existing name |
| cmp f g | SAME or DIFFER, with status 0 or 1 |
| append f g | Append a source of at most 1,524 bytes, creating g if necessary |
| dd f g 1000 500 | Replace g with exactly 500 bytes starting at byte offset 1000, maximum count 1,524 |
| rm f | Return all blocks and clear the directory entry |
| fsck | Check lengths, block counts, ownership and free space. Report errors without repairing |

Normal RV32I tools, shell redirection and pipelines still operate on files up to 1,524 bytes. The guest lookup rejects larger files to prevent a partial read or an out-of-window write. The in-font block commands can handle larger objects directly. They run in TrueType bytecode on the command commit path. No host filesystem, JavaScript file operations or additional renderer API is involved. Multi-file transactions, subdirectories and persistence across new faces are outside this release.

## Disk layout

[The block device](disk.py) maps the guest's 32 virtual records at 0x10000–0x1bfff into a directory and dynamically allocated data. This separates file addresses from code, stream scratch and the previous fixed records. [The guest memory handlers](../build_font.py) expose the device only for cabinet builds. A 1,536-byte virtual record has a 12-byte header and the original 1,524-byte data window.

| Twilight points | Purpose |
|---|---|
| 14000–26287 | 192 data blocks |
| 50600–60839 | 160 additional data blocks |
| 60900–62691 | 32 directory entries, 56 points each |
| 62692–63043 | Free stack, with implicit initial ordering |
| 63044–63576 | Allocation counter, write tracking, rollback buffer and command selector |

Three unsigned bytes share a Y coordinate. Each 192-byte block consumes 64 points. The two extents supply 352 blocks or **67,584 usable bytes**. Each entry holds a name, length, block count and up to 43 physical block numbers. A file is capped at 8,192 bytes, leaving 64 bytes unused in its final block at that length. Empty files consume no data blocks. The physical capacity is attainable with 32 files of 2,112 bytes each. This is a verified configuration, not an upper bound on other encodings or renderers.

The allocator pops a block on demand and returns excess blocks when a file shrinks. Block commands check growth before mutation. When fewer than eight free blocks remain, the ordinary guest write path snapshots one destination for rollback on allocation failure. The transaction scope is one ordinary output file. Conventional pipeline or redirection overflow has its own error semantics below.

The scheduler counts packed disk accesses while the interpreter runs. It shortens busy slices to stay within FreeType's instruction limit. The full-file pipeline `cat f | lower | fields 2` uses 25 of 27 slices in the [paging regression](evidence/paging.json). See [v1.33](../vm/README.md) for the three-way execution cache.

## Verification

[Filesystem tests](test_filesystem.py) exercise 137 commands including rollback, range access, case distinctions, fragmentation, directory exhaustion and a completely full volume. They check outlines and replay on the release font. A separate diagnostic copy reads out the physical points. An independent decoder reconstructs each block list, checks unique ownership and compares every file byte before and after replay. [Results](evidence/filesystem.json) include the raw disk digest. [A negative control](test_integrity.py) deliberately duplicates a block reference in a test copy.

The [native timing report](evidence/timings.md) separates submit latency from ordinary typing. Each disk trial starts with 44 commands that build the volume. The post-fill measurement uses only commands 45–65, including comparisons and rejected operations, while all blocks and directory entries are occupied. The [per-run results](evidence/disk-latency.json) include medians and p95. [Repeated single-file trials](evidence/repeat.md) retain the previous 28-command workload.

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

The standard checks cover 100 commands with 173 rows, 44 Linux comparisons and 296 mixed pipelines. The extra 79 cases compare statuses, replay and redirected file bytes, using host utilities where available and explicit expected bytes for other cases. A temporary diagnostic copy reads file records via a spare glyph after the unmodified release runs. Additional checks cover overflow and recovery on both links.

## Build

Run inside the cabinet directory of the full repository on Linux. Use Python 3.12. The first command installs a pinned Clang distribution. If a different zig is already on PATH, set RVCC to 'python3 -m ziglang cc' to select the Python package.

    python3 -m pip install ziglang==0.13.0 fonttools pillow
    python3 compile_tasks.py
    python3 build.py
    python3 page.py

The generated files are Cabinet134.ttf and demo.html. The page reads the checked-in evidence. Rerun the benchmarks below to measure a local build. Font and HTML generation use shared sources in the parent repository.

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
    python3 test_filesystem.py
    python3 test_integrity.py
    python3 test_volume.py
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
    ./with-font /usr/bin/python3 test_capacity.py disk
    for i in 2 3; do RUN_SUFFIX=-$i ./with-font /usr/bin/python3 test_capacity.py disk; done
    python3 repeat_report.py
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.

For a separate live check, install Playwright for Python and set CHROMIUM to a local Chromium executable before running python3 test_browser.py.
