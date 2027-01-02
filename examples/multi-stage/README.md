# RISC Font v1.44 · *Tandem*

Open [Neon](../../neon/Carbon-Copy-Neon.html) and select **Two C stages**. Alternatively, open the same UTF-8 sheet in Linux Qt 5 with full FreeType hinting.

```sh
copy/with-font python3 copy/editor.py examples/multi-stage/fixtures/Pipeline.txt
```

Each semicolon submits one command. The saved sheet already includes a completed run. To repeat it, type

```sh
cat /data/big | ./lower | ./grep hello > /tmp/result;
status;
stat /tmp/result;
dd /tmp/result p 0 448;
cat p;
fsck;
```

Expect status 0, `result 3584 19`, eight matching lines and `OK`. Save as UTF-8 to keep the uploaded binaries and file history. Opening a saved document in a fresh process replays the journal.

## Build and upload

Use Clang with RV32I support and LLD. The release used Zig 0.13.0's Clang and LLD targeting generic RV32. The 180-byte [lower](../../examples/pipeline-stage/lower.c) image is byte-identical to v1.43. The 476-byte [grep](grep.c) image uses the new stage workspace.

```sh
python3 tools/rfxpack.py --source examples/pipeline-stage/lower.c --output lower.rfx
python3 tools/rfxpack.py --source examples/multi-stage/grep.c --output grep.rfx
python3 examples/executables/encode.py lower.rfx > install.txt
python3 examples/executables/encode.py grep.rfx >> install.txt
```

Paste install.txt into a fresh prompt. Try `echo HeLLo > f;cat f | ./lower | ./grep hello;`. Explicit paths select disk programs. Bare names in a pipeline select resident commands. Up to three positions can each run an uploaded binary, including multiple instances of the same file.

The sample grep searches for a case-sensitive literal in text and accepts lines of up to 2,047 bytes before the newline. It adds a newline to a final unterminated line. Its exit status is 0 for matches, 1 for no matches and 2 for a read, write, workspace or length error. The final stage supplies the pipeline status.

## How it works

All three images are linked at 0x2800. If a second program overwrites that window, the return address of the first program points into someone else's instructions. The font now checks each path, execute bit and RFX4 image before opening the output file. It keeps one immutable image per slot in TrueType twilight points, using two bytes per point. The three 2 KiB working areas are packed separately to keep mutable data away from code and filesystem metadata.

The cooperative scheduler writes the incoming queue offset to guest port 0x24081 while still executing resident instructions. When a different image is needed, the hint interpreter restores it into the execution window, sets the executable length and invalidates decoded instructions. The guest then resumes with the saved stack and registers. Each slot has its own entry point, stream callbacks and workspace pointer. This happens inside the font. The Qt editor and the existing HarfBuzz/FreeType WebAssembly renderer only handle the document and its display.

Use `r_read` and `r_write` on descriptors 0 and 1. Handle short reads and EOF. The optional `r_workspace(api)` returns a scratch pointer for a scheduled stage. Initialise the bytes you need. Storage can be reused by subsequent commands. The 256-byte task stack includes scheduler frames. Each image can contain up to 1,024 bytes of code and read-only data. All tasks share a bounded command budget of 248 glyphs and a ceiling of 262,144 dynamically decoded guest instructions. Expensive loops can exhaust that budget. The filesystem and file descriptor table remain shared.

## Reproduce the tests

```sh
python3 examples/multi-stage/verify.py
examples/multi-stage/check.sh
```

The verifier checks the recorded samples, binaries, transcripts and readback hashes. Live runs use PyQt5 and Playwright with Chromium. Set QT_PYTHON or CHROMIUM to override the executables.

Each editor pastes the two installers and setup commands, types the pipeline, saves and exits. A new process opens the file, checks the visible results, truncates the output to seven bytes and runs the pipeline again. Additional cold processes recover the original input and both outputs using dd, cat and a pixel decoder. The 8,192-byte fixture includes a match spanning a 64-byte pipe boundary. Qt and Chromium produced identical UTF-8 documents at both checkpoints.

[Additional Qt tests](test_edges.py) run three different binaries, two grep stages, and three [mark](mark.c) instances that check both ends of their private workspaces during a 512-byte copy. They check the no-match exit status, an unterminated line and a denied executable before output creation.

Typing measures individual keys through Qt event processing or Chromium's rendered event and a layout read. These timings exclude paste, semicolon execution and cold replay. Physical display latency is outside the measurement.

| Linux editor | Pipeline p95 / max | All keys p95 / max | Keys ≥20 ms | Execution | Cold open |
|---|---:|---:|---:|---:|---:|
| Qt 5.15.15 | 6.38 / 7.94 ms | 12.32 / 37.97 ms | 23 | 1.83–1.93 s | 6.48 s |
| Chromium 133 | 15.10 / 19.20 ms | 16.60 / 39.80 ms | 11 | 2.18–2.21 s | 4.84 s |

Each editor recorded 104 pipeline keys over two runs and 677 keys including inspection commands. Every pipeline key stayed below 20 ms. The slower keys occurred during other commands. See [raw samples](evidence/).
