# RISC-Font v1.32 — Paging

Open [the standalone demo](demo.html) and choose **Run job**. The font builds a 1,524-byte file, extracts two fields with a comma between them and counts the output. Expect **16 16 144** and two page faults. Choose **Two paged stages** and run again for **16 16 96** and four faults.

    cat f | fields -o, 1,2 | wc;
    fields 1-2 f | fields 2 | wc;

To try the new command in an empty session, type the following.

    echo blue:green:red > f;
    fields -o, 1,3 f;

The output is `blue,red`. This is a small project-specific filter. Its syntax is `fields [-s] [-dX] [-oY] LIST [file]`. Select columns 1 to 128 with numbers, comma-separated lists, ranges like 1-3 and open ranges like 2-. Output follows input order, deduplicating overlapping ranges. The input delimiter defaults to a colon. Output uses the input delimiter unless overridden. The -s option skips lines without a delimiter. Downstream stages read stdin.

## Executing a larger program

The 1,072-byte RV32I binary in [tasks/fields.bin](tasks/fields.bin) was compiled from [fields.c](tasks/fields.c) with the same freestanding C toolchain as cut. Each stage still has one frame of 200 instructions. Only the mapped portion can be fetched from it.

1. The guest selects a banked stage and yields at the existing binding gate. Its virtual instruction range starts at 0xc000, 0xc640 or 0xcc80 according to stage. Data addressing is unchanged.
2. The font checks the program counter against the actual linked size, then the current page. A valid fetch outside the page yields before dispatch. The scheduler saves the same PC and the guest context. Invalid addresses still trap.
3. Two unencoded composite components split the catalogue by program ID parity. Each page occurs once. The next matching component services one request. Its parent relocates immediate pointers, writes the frame to twilight storage and publishes its tag. Later glyphs restore volatile storage from that backing. A missing page cannot complete the handoff.
4. The guest retries the saved instruction. In fields, calling the parser loads page one. Returning loads page zero again. The trace counts those two instruction faults separately from the initial mapping. A repeated command may hit the entry page and still fault twice.

FreeType performs these steps while hinting. GSUB supplies the bounded sequence of components. The browser reads the counters and screen from the final outlines. Neither the browser nor the Qt launcher chooses pages or interprets guest instructions.

### Why 484 and 588 bytes?

At a fixed 800-byte split the parser crossed the boundary repeatedly. A full-file three-stage job exhausted its 27 slices. [The planner](paging_plan.py) considers all aligned splits that fit both frames over time. It penalizes branch and jump crossings, especially backward edges, then prefers procedure returns and balanced cuts. It selected the end of the main function at 484 bytes. The same binary now finishes the job in 18 slices. This heuristic cannot predict every indirect branch or data-dependent path.

| Resource | v1.31 | v1.32 |
|---|---:|---:|
| Compiled C utilities | 21 | 22 |
| Largest tested binary | 788 B | 1,072 B |
| Virtual code limit per stage | 800 B | 1,600 B |
| Active code limit per stage | 800 B | 800 B |
| Executable catalogue, each binary counted once | 8,112 B | 9,184 B |
| Library components | 3 | 2 |
| Free glyph IDs | 34,057 | 34,057 |
| Conservative resident code headroom | 1,560 B | 1,540 B |
| Font bytes | 3,792,836 | 3,776,076 |

The additional glyph used to detect draft input balances the removed library component. The catalogue still has a 65,535-byte instruction budget per component and 127 program IDs. Programs larger than 1,600 bytes need another design. Frequent cross-page jumps can exhaust the slice budget even for a small binary. In particular, `cat f|lower|fields 2` used all 27 slices on the full test file.

## Evidence

[In-font traces](evidence/paging.json) cover first, middle and last stage execution, a repeated command, dual invocation and replay. The negative control disables only the second page of fields. Another utility in the same component still works, while the paged call fails. [File readback](evidence/fields.json) covers eight comparisons with GNU cut and six error cases. See also the [cache tests](evidence/banks.json), [catalogue](banks.json) and [resident pool](pool.json).

## Typing while a file is full

A nonempty draft uses a GSUB marker to retain the latest display ordinal and omit completed writer trains. After the full sample, shaping the paragraph with a five-character draft produced 1,065 glyphs versus 1,682 at submission. The semicolon restores the five-slot submission window. End pasted commands with a semicolon. Use the import prompt on a fresh face for longer transcripts. Editing history or starting with an already populated regular sheet can leave missing state.

The four post-fill commands produced 92 ordinary keys with a median of 11.25 ms and a 95th percentile of 15.92 ms. A single key exceeded 20 ms. The median semicolon cost was 286.68 ms.

The 28-command workload is unchanged from v1.31. The separate paged test types four fields commands after filling f, then verifies the redirected file size. [Timing tables](evidence/timings.md) separate semicolon cost, ordinary keys and the post-fill subset. [Repeated file runs](evidence/repeat.md) show variability. The 20 ms target is a median for ordinary Qt keys.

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

Use a small input for expanding filters. Newline converters are filters and leave the original file alone. Use xxd to inspect nonprinting characters. The earlier [cut](../toolchain/README.md) and [12 scheduler commands](../redirect/README.md) remain available, giving 34 names on this pipeline path. Classic shell commands such as sort, sed and uniq retain their separate parser and buffering limits.

## Capacity and failure modes

The font contains the command registry, guest programs, emulator, scheduler, pipes and files. The HTML uses the same font in FreeType WASM and draws the resulting outlines. There is no utility implementation in JavaScript.

Each interstage link now counts bytes in addition to tracking its live 64- or 128-byte buffer. The guest discards writes that exceed the 1,524-byte total and lets the producer finish. Earlier chunks can still reach the next stage. The shell prints ERR and returns status 1 after overflow. Treat any output as partial. For example, `unix2dos f | wc;` on the full sample adds 16 bytes and exceeds that limit. The original file remains intact. Redirection has its own capacity check and can report REDIR FULL.

A job gets up to 27 slices. Resident code gets up to 2,560 instructions per slice. After the bank gate the quota drops to 1,792 to leave FreeType enough time to restore the mapped records. Full-file encoding and very narrow folds may exhaust the instruction or display budget. The editor accepts 128 characters per command, 101 slots, 48 result rows per command and 176 rows of history. Each started group of 29 characters consumes a slot.

## Performance

Host scheduling varies. The same-machine comparison is descriptive and does not isolate a single cause.

See [native Qt timings](evidence/timings.md), [per-key CSV](evidence/comparison.csv) and [file checkpoints](evidence/utilities.json). Baseline and release use the same 100 commands. The separate 28-command workload creates the full file and exercises old and new C stages. Ordinary typing excludes the semicolon that executes each job. The numbers are offscreen Qt key delivery and event processing times.

The standard checks cover 100 commands with 173 rows, 44 Linux comparisons and 296 mixed pipelines. The extra 79 cases compare statuses, replay and redirected file bytes, using host utilities where available and explicit expected bytes for other cases. A temporary diagnostic copy reads file records via a spare glyph after the unmodified release runs. Additional checks cover overflow and recovery on both links, 34 cut cases and 70 host cut comparisons.

## Build

Run inside the paging directory of the full repository on Linux. Use Python 3.12. The first command installs a pinned Clang distribution. If a different zig is already on PATH, set RVCC to 'python3 -m ziglang cc' to select the Python package.

    python3 -m pip install ziglang==0.13.0 fonttools pillow
    python3 compile_tasks.py
    python3 build.py
    python3 page.py

The generated files are Paging132.ttf and demo.html. The page reads the checked-in evidence. Rerun the benchmarks below to measure a local build. Font and HTML generation use shared sources in the parent repository.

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
    python3 test_paging.py
    python3 test_fields.py
    python3 test_sdk.py
    python3 test_toolchain.py
    python3 test_utilities.py
    python3 test_overflow.py
    ./benchmark baseline
    ./benchmark paging100
    ./with-font /usr/bin/python3 test_capacity.py cut
    for i in 2 3; do RUN_SUFFIX=-$i ./with-font /usr/bin/python3 test_capacity.py cut; done
    ./with-font /usr/bin/python3 test_capacity.py paged
    python3 repeat_report.py
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.

For a separate live check, install Playwright for Python and set CHROMIUM to a local Chromium executable before running python3 test_browser.py.
