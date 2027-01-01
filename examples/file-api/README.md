# RISC Font v1.41 · *Wayfinder*

Open [Neon](../../neon/Carbon-Copy-Neon.html) locally and choose **C filesystem ABI**. Or open the same experiment in Linux Qt with full FreeType hinting and PyQt5.

```sh
./copy/with-font python3 copy/editor.py examples/file-api/evidence/relay/qt.txt
```

In Qt, use Ctrl+Home, End and Left once. Keep the insertion point at the top prompt. A literal semicolon submits each command.

```sh
echo new message > /data/test;
./relay test;
cat /tmp/test;
cmp /data/test /tmp/test;
fsck;
```

Expect `/tmp/test bytes 12`, `new message`, `SAME` and `OK`. Save as plain UTF-8 and close the entire application. Open the saved sheet in a fresh process. Try `cat /tmp/test;` and `./relay test;` again. The document replays the program installation and file operations. Open only trusted documents.

## What changed

In [v1.40](../../examples/directory-pipeline/README.md) the shell could bind a file named in a command line. It couldn't see a pathname that a program assembled later. In [relay.c](relay.c) the application gets only a leaf name. It builds two paths on its own stack, opens both files at once and loops over 32-byte binary reads and writes. Neither path is present in the invocation. Changing the argument changes both paths.

[stamp.c](stamp.c) takes the entire path from its caller. Try the [stamp sheet](evidence/stamp/qt.txt) with `./stamp /data/sub/other;cat /data/sub/other;`. [probe.c](probe.c) tests helper functions, an embedded zero byte, descriptor position, a read-only view, unlinking, slot reuse and invalid names.

### Inside the font

1. The [ROM builder](../../kernel/firmware.py) redirects the shared file lookup routine to [RV32I code](../../kernel/file_find.S). The guest reads the NUL-terminated string through ordinary loads, so stack data, argument strings and read-only literals all work.
2. Byte stores to the virtual device at `0x24000` carry up to 128 path bytes plus a terminator. Reading offset 0 looks up a record. Reading offset 1 allows creation of a missing leaf. The [TrueType handler](../../kernel/pathport.py) preserves guest registers and invokes the same directory walker used by the shell. The temporary bytes live in twilight points so a scheduler yield cannot lose half a path.
3. A zero result means failure. A positive result identifies one of the 32 records. Guest firmware converts it back to the existing virtual address. Reads, writes, views and seeks use the record already bound to the descriptor. The shell retains its private short names for the pipeline parser.
4. Switching dirty records finalizes the previous allocation. Unlink followed by immediate recreation must release the old blocks even if the allocator chooses the very same record. The probe specifically tests this sequence.

The TTF contains the CPU, firmware and path handling. The Qt widget and browser don't implement filesystem operations. The web demo embeds the same font and the existing HarfBuzz and FreeType layout module.

### Guest C contract

Use the existing [api.h](../../include/api.h) or [minicrt.h](../../include/minicrt.h) entry points. The struct layout, syscall numbers and `fs_version == 2` are unchanged because older startup code checks equality. The header constants describe this release. A version-2 table alone cannot detect path support on older fonts.

```c
int fd = r_open(api, "/tmp/log", R_O_WRONLY | R_O_CREAT | R_O_TRUNC);
if (fd < 0) return 1;
int count = r_write(api, fd, "hello\n", 6);
r_close(api, fd);
return count == 6 ? 0 : 2;
```

- Absolute and working-directory-relative names, including `.` and `..`, work with `RS_OPEN`, named `RS_VIEW`, `RS_UNLINK`, `read_file` and `write_file`. Create directories with the shell. Missing parents and directory targets fail.
- Use printable ASCII names without spaces, seven bytes per component, up to 128 bytes for a path. The walker allows 33 component steps. Directory entries and files share 32 slots.
- Four regular descriptors are available. The regular descriptor window holds 1,524 bytes per file. The older text write helper accepts 128 bytes. The 8,192-byte streaming windows remain specific to the shell scheduler. Applications use the guest API and cannot open host files.
- The RFX4 loader still accepts a 1,024-byte image plus its 16-byte header. Freestanding RV32I programs must fit the existing memory and execution budgets.

## Build and verify

With Python 3, Clang targeting RV32I and LLD on PATH, run `examples/file-api/build.sh`. The shipped images used Zig 0.13.0's Clang frontend with `-target riscv32-freestanding -mcpu=generic_rv32 -fno-sanitize=all` and its ld.lld. RV_CLANG and RV_LLD select wrapper executables. An installer is one line of ordinary guest commands. Paste [relay.txt](relay.txt) into a fresh prompt, then enter `rm pkg.b64;mkdir data;mkdir tmp;echo Hello from C > /data/note;./relay note;`. No font rebuild is needed for a different application.

For a full release rebuild and tests use the repository root. The test environment needs PyQt5 and Playwright with Chromium. Set CHROMIUM to the executable if required.

```sh
python3 copy/build.py
python3 neon/build.py
python3 neon/verify.py
examples/file-api/check.sh
python3 examples/file-api/test_demo.py
copy/with-font /usr/bin/python3 examples/file-api/test_capacity.py
ENGINE=chromium examples/directory-pipeline/check.sh
```

The restart tests install an application via clipboard and type all commands one key at a time. Fresh processes verify the saved sheet from pixels and run more commands. The capacity test compares a 1,524-byte copy, replaces it with six bytes and checks the allocation. The separate pipeline audit reads all 8,192 input and 3,584 output bytes back from rendered rows. Its JSON reports are in [evidence/pipeline](evidence/pipeline), with Qt filenames ending in `-1.json`.

### Measured typing

Run `python3 examples/file-api/timings.py` for pooled key-to-render results. Each pass covers 556 ordinary keys per editor, excluding paste, semicolon submission and cold opening. These measurements end at Qt event processing or the web demo's rendered event with a forced caret layout. They exclude physical display scanout.

| Linux editor | Pass | Median | p95 | Maximum | Keys ≥20 ms |
|---|---|---:|---:|---:|---:|
| Qt 5.15.15 | First | 3.75 ms | 6.77 ms | 19.84 ms | 0 |
| Chromium 133 | First | 6.70 ms | 13.80 ms | 43.60 ms | 5 |
| Qt 5.15.15 | Repeat | 3.77 ms | 6.92 ms | 19.48 ms | 0 |
| Chromium 133 | Repeat | 5.80 ms | 12.00 ms | 57.00 ms | 2 |

The first pass overlapped regression testing. The second ran all three applications sequentially in the recorded `serial/` run. New runs use `sh examples/file-api/check.sh`. Pass the printed run directories to `python3 examples/file-api/timings.py` to compare them. Both passes met a p95 target of 20 ms. Chromium exceeded 20 ms on some individual keys.
