# RISC Font v1.37 · *Sneakernet*

Run a separately compiled RISC-V C program in an existing prompt. The program travels in printable text. You can copy the same text into either editor.

## Try it

1. Open Neon and choose **New**. In Linux Qt, use the [Qt setup](../../copy/README.md) with RISCFont-v1.50.1.ttf and Prompts.txt. Keep at least 18 of the 101 slots free.
2. Type `echo live;`. The semicolon submits a command. Leave the next prompt empty.
3. Copy the entirety of [Paste.txt](Paste.txt) and paste **once**, without a trailing newline. In Neon the same text is under **Help → Paste a compiled C program**. Wait for `LOADED`.
4. Type `vowels Sneakernet;` to see `Vowels: 4`. The program counts ASCII vowels irrespective of case. `programs;` includes the new name on the first line.
5. Save the UTF-8 document, quit the whole editor or browser and reopen the saved document in a new process. In Qt position the caret as before. Try `vowels AEIOU;` and `vowels rhythm;`. Expect 5 and 0. Try `unload vowels;` followed by `run vowels;` to see `NO APP`.

Only use trusted programs and journals. Opening a sheet replays its commands. Unloading releases a catalogue slot and leaves earlier text in the document.

## Build another program

From the repository root, with Python 3, Clang targeting RISC-V and LLD on PATH, run

```sh
python3 tools/rfxpack.py --source examples/upload/count.c --output /tmp/vowels.rfx
python3 examples/upload/encode.py /tmp/vowels.rfx > /tmp/Paste.txt
```

The checked-in example used Clang and LLD from Zig 0.13.0 via the RV_CLANG and RV_LLD wrapper settings. Compiler versions may change the resulting bytes. No font rebuild is involved. Use [count.c](count.c) and [api.h](../../include/api.h) as a starting point. The ABI is RV32I ILP32, with a flat image linked at 0x2800, up to 1,024 bytes of code and read-only data plus a 16-byte RFX4 header. Use the stack for writable data. Choose an unused name of one to seven characters matching `[a-z][a-z0-9_]{0,6}`. Existing commands and ROM names can take precedence. Pass `--name other` to the encoder to change the name. The shell accepts up to three named images at once.

## What the font does

[upload.py](../../kernel/upload.py) emits TrueType functions into the TTF. The ordinary document input path supplies each semicolon-terminated line. No editor interprets the transfer protocol.

- `install NAME;` starts a fresh transfer and discards unfinished staging data. The existing installed program stays usable.
- `data HEX;` appends lowercase hex pairs to a bounded area in TrueType twilight points. The encoder uses 55 bytes per full line so each fits in four 29-character journal slots.
- `commit CHECK;` checks a four-digit lowercase hex value. Starting at zero, the encoder and font both compute `(33 * check + byte) & 65535` across the complete RFX4 file. This detects accidental errors and provides no authentication. The font supplies the bytes to the existing RISC-V loader as a named attachment. The guest checks the header, size, entry and available slots before replacing an image. `LOADED` confirms installation.
- `abort;` cancels staging. After `UPLOAD ERROR` or a rejected image, paste the complete line afresh. Every attempt consumes document slots.

The font contains neither the example executable nor its answers. The browser Help panel includes a copy of the printable installation text. The document stores that text, and rendering it in a fresh process repeats installation. This costs replay time and journal space. The 188-byte sample needs 16 slots to install. A maximum-size image needs 78, so start on a blank sheet for large programs.

## Verification

Run `examples/upload/check.sh` from the repository root with Linux Qt 5, PyQt5, Playwright Python and Chromium available. Set CHROMIUM for a custom browser executable. Each editor starts once to paste using Ctrl+V and save, then again to reopen, run different inputs and unload. Tests decode rendered pixels and compare the two saved files byte for byte. The web test uses the bundled HarfBuzz and FreeType WASM renderer. The Qt test uses QPlainTextEdit with native hinting. Both use the same TTF.

```sh
copy/with-font /usr/bin/python3 examples/upload/test_limits.py
copy/with-font /usr/bin/python3 examples/upload/test_limits.py max
```

[Recorded runs](evidence/) include ordinary key timings and the exact UTF-8 documents. Times measure key delivery through editor layout and rendering, excluding display refresh. Command submission, single-paste processing and document open are separate operations. Opening a saved sheet re-executes earlier commands. The 20 ms target refers to ordinary typing. Shared machines can introduce slow individual keys.

### Measurements from this build

| Workload | Qt 5.15.15 p95 | Chromium 133 p95 |
|---|---:|---:|
| Install session, 26 normal keys | 3.22 ms | 7.4 ms |
| Fresh process, 68 normal keys | 3.03 ms | 9.5 ms |
| 8 KiB pipeline setup and execution, 1,373 normal keys | 4.51 ms | 10.7 ms |

In the install and restart tests combined, Qt peaked at 5.78 ms. Chromium had one 23.6 ms key after reopening. One clipboard paste including all six submissions took 676 ms in Qt and 529 ms in Chromium. Reopening took 876 ms and 702 ms respectively.

The separate [pipeline regression](evidence/pipeline.json) recovered all 8,192 input and 3,584 output bytes in both engines. In the 1,373-key write run, Qt peaked at 17.56 ms. Chromium had five keys at or above 20 ms and peaked at 55.1 ms. The 37 characters of the pipeline command itself stayed below 20 ms in both. The later Qt byte audit recorded six slower keys out of 385. These measurements show typical performance, with no hard latency guarantee.
