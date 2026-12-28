# RISC-Font v1.35 · Long Division

Open [demo.html](demo.html) offline. Choose **Run 8 KiB pipeline** on a blank sheet. The button supplies a sequence of ordinary commands from [fixture.py](fixture.py). A 1,024-byte mixed-case seed is copied and appended seven times inside the font.

```sh
stat big;
cat big | lower | grep hello > result;
status;
stat result;
fsck;
```

The font reports `big 8192 43`, status `0`, `result 3584 19` and `OK`. The last number in each stat line counts allocated blocks. To see the final match, type `dd result last 3536 48;cat last;`. The test fixture contains 128 lines, with 48 selected. Some occurrences of “HeLLo” cross 64-byte pipe and 192-byte disk boundaries.

## What executes where

The release is [Division135.ttf](Division135.ttf). The shell, RV32I guest, stage programs, scheduling, memory mapping and filesystem execute through TrueType instructions. The HTML embeds this same TTF and FreeType WASM. It submits input, applies the font's substitution rules and draws the returned outlines. Once the font reports a completed job, the viewer skips unused continuation glyphs. It implements none of the commands. The native test uses ordinary Qt editor keystrokes without a shell callback.

The 98 slices for the demonstration are measured from the font. They include guest execution and yielding between continuation glyphs. Each submission can use 176 slices, up from 27. The slice quota shortens after heavy disk access, including the initial part of a slice. Large writes no longer monopolise the renderer during an aligned copy. The 128- and 64-byte interstage pipes remain bounded.

- [jobs.S](jobs.S) checks the stage chain and binds the source and target before execution. [scheduler.S](scheduler.S) maintains separate totals and live pipe occupancy.
- [The memory handlers](../build_font.py) and [disk.py](disk.py) expose two 8 KiB apertures starting at guest addresses 0x20000 and 0x22000. The original 1,536-byte directory mapping remains available to small jobs. Wide requests walk the existing 192-byte block chains.
- [streams.S](streams.S) keeps the literal matcher state across reads and writes matching lines on a newline or EOF. A wide job permits only resident stages. Its three private line buffers share otherwise idle executable cache storage. On first use the font invalidates the corresponding cache tags. Three bytes share one vertical twilight coordinate. Each buffer has room for an 8,192-byte input and an added newline.
- A low-space write snapshots one destination. Restoring a large target uses idle page storage for up to 43 blocks. A failed allocation reports DISK FULL. A size overflow reports REDIR FULL and follows the earlier truncation rules. Source and destination aliases are rejected.

## Scope

For a source larger than 1,524 bytes, use the streaming job dispatcher with cat/pump, lower, upper, literal grep, wc or tally. Including a compiled stage such as lower selects this path. Whole-file C utilities, legacy commands and small-input expansion retain the previous limits. Unsupported wide chains are rejected. Console output remains capped at 48 rows, so redirect a large result and inspect it with dd. The instruction budget is finite, and arbitrary workloads can still exceed it. The disk lives in a renderer session. Durable document checkpoints are planned for Carbon Paper.

## Measurements

Linux Qt 5 offscreen, 40 px, full native hinting. The timer covers key dispatch and event processing. It excludes screen hardware latency. The semicolon submits the job synchronously. The editor can block during that submission. Runs used a shared machine with variable CPU load.

| 8 KiB run | Ordinary keys | Median key | p95 key | Median while typing the pipeline | Pipeline submit |
|---|---:|---:|---:|---:|---:|
| 1 | 1,373 | 12.66 ms | 25.38 ms | 16.41 ms | 3.16 s |
| 2 | 1,373 | 11.83 ms | 42.20 ms | 17.20 ms | 2.83 s |
| 3 | 1,373 | 8.40 ms | 21.55 ms | 7.59 ms | 4.91 s |

The median typing target was met in each run. Some individual keys exceeded 20 ms. [Per-run statistics](evidence/long-times.json) and raw CSVs include setup, the command and verification keystrokes. No typing during synchronous execution was measured.

## Evidence and reproduction

The four suites cover 100 original commands, 44 Linux comparisons with statuses, 296 mixed pipelines and 137 filesystem commands. [Regression log](evidence/regressions.log) · [HTML checks](evidence/html.log) · [long-input tests](evidence/division.json) · [error paths](evidence/edges.json).

[test_division.py](test_division.py) first checks rendered output on the unmodified TTF. A separate test copy uses diagnostic glyphs to read back all 67,584 physical data bytes and the directory. An independent decoder checks ownership, sizes and file contents before and after reverse replay. The expected bytes come from GNU tr and grep. The 8,192-byte single-line case uses NUL padding and grep's text mode. Other cases cover 1,524 and 1,525 bytes, no matches, same-file rejection, final newline expansion, and recovery after a full-disk write to a 40-block target.

```sh
LC_ALL=C tr A-Z a-z < evidence/input.bin | LC_ALL=C grep -F hello | cmp - evidence/unix-reference.bin
```

Use a full clone. The parent directory supplies the pinned guest ROM, emitter and renderer. The preceding releases supply the comparison font and labelled archival screenshots. Linux dependencies include Python 3.12, fontTools, Pillow, GCC, Fontconfig, system FreeType, GNU tools, Node 20+ and system PyQt5 at /usr/bin/python3. Guest binaries are checked in. To recompile C stages first, install ziglang 0.13.0 and run python3 compile_tasks.py.

```sh
cd longdivision
python3 build.py
python3 page.py
./with-font /usr/bin/python3 try_qt.py
# Optional full validation refreshes the measurements and demo.
./verify.sh
```

The standalone HTML also runs in the Node integration check with a DOM and canvas substitute. That test exercises the embedded FreeType runtime and compares glyph pixels against native Qt. It does not measure browser paint latency.
