# RISC Font v1.42 · *Aqueduct*

Choose **8 KiB C copy** in [Neon](../../neon/Carbon-Copy-Neon.html). For Linux Qt with full FreeType hinting and PyQt5, open the saved UTF-8 document from the repository root.

```sh
./copy/with-font python3 copy/editor.py examples/stream-copy/fixtures/Relay.txt
```

In Qt press Ctrl+Home, End and Left once. Each semicolon runs a command. The sheet already contains the program, both directories, an 8,192-byte input and a completed copy. To prove the program recreates the output, try the following on that sheet.

```sh
truncate /tmp/big 7;
stat /tmp/big;
./relay big;
status;
stat /tmp/big;
cmp /data/big /tmp/big;
fsck;
```

Expect `big 7 1`, `/tmp/big bytes 8192`, status 0, `big 8192 43`, `SAME` and `OK`. Save as UTF-8, exit and reopen. The document stores commands and reconstructs the files by replay. Only open trusted sheets.

## Sharing the large-file windows

The existing [relay.c](../../examples/file-api/relay.c) constructs both paths and calls the numbered guest API. Its [612-byte executable](../../examples/file-api/relay.rfx) and paste line are unchanged from v1.41. The application transfers 256 chunks of 32 bytes. No editor code or host callback reads or copies guest files.

The old virtual address layout places record headers 1,536 bytes apart. With 12 bytes of header, using the remaining 1,524 bytes as an inline buffer makes the next byte overlap another record. The shell's streaming jobs already solve this by mapping a record's blocks into a larger contiguous address range.

The [firmware linker](../../kernel/firmware.py) installs [RV32I routines](../../kernel/file_find.S) for descriptor operations. RS_OPEN accepts large records while callers relying on inline pointers retain the previous guard. Descriptors keep their stable header pointer, mode and individual cursor. Each RS_READ or RS_WRITE selects the descriptor's record in the existing scheduler window and adds the cursor to the window base. Reads use 0x20000 and writes use 0x22000. Selecting again on each operation permits interleaved file descriptors. The existing disk device maps each byte to its packed 192-byte block.

RS_SEEK accepts signed offsets from −8192 through +8192 with the final position bounded by file length. RS_WRITE rejects a request crossing 8,192 bytes before copying. The image instruction limit was raised from 1,536 to 8,192 dynamic instructions for this firmware so small-buffer loops can finish. The per-command continuation limit still applies. The file table, four-descriptor limit and syscall numbers are unchanged. The small text helpers and RS_VIEW retain their earlier limits. Use descriptor calls for large files.

## Verification

From the repository root, use the existing Python build environment, Linux PyQt5 and Playwright with Chromium. Set CHROMIUM if using a separate executable.

```sh
python3 font/build.py
python3 neon/build.py
examples/stream-copy/check.sh
python3 examples/stream-copy/verify.py
python3 neon/verify.py
```

The driver pastes the original installer and types the setup. Separate fresh processes reopen the saved document, overwrite a truncated copy, overwrite a full copy, and audit each file through eight 1,024-byte dd and cat operations. Qt widget pixels and web canvas pixels are decoded independently of the font's memory. The expected pattern has a distinct final line ending in END. Both saved documents match across editors. The four recovered files share SHA-256 `9e9905e8118fd35396cc257cdf7355bbfa6559e034f4e67da42effc007d4d7c1`.

A second cross-compiled [test program](edges.c) checks three descriptors, independent offsets, crossing byte 1,524 with embedded NUL data, signed seeks, EOF, read-only permissions, writing the final byte, and rejecting writes past the end. Rebuild with `python3 tools/rfxpack.py --source examples/stream-copy/edges.c --output examples/stream-copy/edges.rfx` and `python3 examples/executables/encode.py examples/stream-copy/edges.rfx > examples/stream-copy/edges.txt`.

| Linux editor | Ordinary keys | Median | p95 | Maximum | Keys ≥20 ms | First copy | Copy after truncation |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qt 5.15.15 | 1,217 | 4.92 ms | 9.25 ms | 33.97 ms | 21 | 819 ms | 792 ms |
| Chromium 133 | 1,217 | 9.40 ms | 15.60 ms | 90.90 ms | 30 | 927 ms | 824 ms |

The [samples](evidence/) cover setup, copies and audits. Timing runs from a normal key event through Qt event processing or the web rendered event with caret layout. Paste, semicolon execution, cold open and physical scanout are excluded. Some runs overlapped other regression tests. Both pooled p95 values were under 20 ms. This was not a hard deadline for every key. Chromium's 56-key full overwrite run had a p95 of 20.3 ms.
