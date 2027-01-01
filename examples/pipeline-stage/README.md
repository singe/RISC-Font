# RISC Font v1.43 · *Splice*

Open [Neon](../../neon/Carbon-Copy-Neon.html) and select **C pipeline stage**. For Linux Qt 5 with full FreeType hinting, run this from the project root.

```sh
copy/with-font python3 copy/editor.py examples/pipeline-stage/fixtures/Pipeline.txt
```

The sheet contains an executable and a mixed-case 8,192-byte file. Type at the prompt and finish each command with a literal semicolon.

```sh
cat /data/big | ./lower | grep hello > /tmp/result;
status;
stat /tmp/result;
dd /tmp/result p 0 448;
cat p;
fsck;
```

Expect status 0, `result 3584 19`, eight matching lines and `OK`. Saving the UTF-8 document preserves the commands, including the uploaded program. A cold open replays them. Keep the prompt and trailing markers intact.

## Build a filter

Use Clang targeting RV32I and LLD. The packaged samples used Zig 0.13's Clang and LLD with the generic RV32 target. Compiler versions can change the image size and timing.

```sh
python3 tools/rfxpack.py --source examples/pipeline-stage/lower.c --output lower.rfx
python3 examples/executables/encode.py lower.rfx > paste.txt
```

Paste the contents into a fresh prompt. Try `echo HeLLo > f;cat f | ./lower;`. To write your own filter, start with [lower.c](lower.c). Use the existing RiscAPI entry point, read fd 0 until EOF and write to fd 1. A read can return fewer bytes than requested. [pick.c](pick.c) reads seven bytes at a time and writes individual bytes. [tag.c](tag.c) prints its arguments and exits early.

## Inside the font

The path binder checks the execute bit, RFX4 header, entry and image bounds before it hands a private token to the guest scheduler. The scheduler can place that task first, between filters, or last. The guest [adapter](../../kernel/stage.S) passes a RiscAPI table with the current task's input and output callbacks. These callbacks yield on empty or full pipes. If the application returns early the adapter drains upstream data so the producer can retire. The final stage supplies the status.

The 1,024-byte executable area at 0x2800 holds one uploaded image per pipeline. Use an explicit path such as `./lower` or `/bin/pick`. Bare names select resident stages in a pipeline. The three-stage limit still applies. This runs freestanding guest code within the existing ABI, stack and execution limits. Keep stack usage small. The 256-byte task stack also holds the adapter and suspended scheduler frames. Use the 64-byte buffer in lower.c as a starting point.

Dynamic instruction decoding made the old 20-block slice exceed FreeType's execution limit. Uploaded pipelines now use at most 14 blocks per glyph, with 176 glyphs available per command and a separate 131,072-instruction ceiling on dynamic code. An expensive program can exhaust the train sooner. The HTML uses the same layout.wasm as v1.42. Neither editor implements a filter or interprets the executable.

## Verification

```sh
python3 examples/pipeline-stage/verify.py
SPLICE_SUITE=crossroads python3 examples/pipeline-stage/verify.py
# Live tests require PyQt5, Playwright and Chromium. Set QT_PYTHON or CHROMIUM as needed.
examples/pipeline-stage/check.sh
SPLICE_SUITE=crossroads examples/pipeline-stage/check.sh
```

The tests paste the installer and setup, type the pipeline, save, exit and reopen in another process. They truncate the output to seven bytes before rerunning. Separate cold processes read both files through dd and cat. The test decodes visible pixels and compares every byte with an independent expectation. Qt and Chromium produced identical original and repeated documents. A separate Qt test installs tag under the name lower to check dispatch, exercises all three positions and rejects missing, non-executable and malformed files.

The demo uses copy and append to keep the document short. The second suite retains the longer v1.40 setup. These are distinct inputs with the same byte counts. Measurements cover 100 pipeline keys per editor across two runs, and 553 keys including inspection commands. Qt measures key dispatch through event processing. Chromium measures keydown through the editor's rendered event and a layout read. Neither measures physical display latency. Paste, semicolon submission and cold replay are separate.

| Demo on Linux | Pipeline p95 / max | All keys p95 / max | ≥20 ms | Pipeline submission | Cold open |
|---|---:|---:|---:|---:|---:|
| Qt 5.15.15 | 3.86 / 5.30 ms | 5.24 / 12.37 ms | 0 | 1.59–1.63 s | 4.73 s |
| Chromium 133 | 11.70 / 15.10 ms | 12.20 / 56.50 ms | 5 | 1.67–1.68 s | 3.67 s |

On the longer Crossroads sheet, all-key p95 was 9.88 ms in Qt and 14.2 ms in Chromium. 18 Qt keys and six Chromium keys reached 20 ms. The pipeline itself had one 21.11 ms Qt key. See [demo measurements](evidence/) and [longer sheet measurements](crossroads/) for all samples.
