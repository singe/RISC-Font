# RISC-Font v1.36 · Carbon Paper

Open [demo.html](demo.html) offline. Enter `echo hello > note;` and choose **Save checkpoint**. Close the tab, open the HTML again, choose **Open checkpoint** and select the downloaded .rfcp.txt file. Enter `cat note;fsck;` to recover the text and check the disk. **Test restart** does the same round trip in memory without downloading a file.

Or open [the sample](evidence/fragmented.rfcp.txt) and run the following commands.

```sh
cat a;
stat big;
stat result;
fsck;
```

Expect keep, 8,192 bytes in big, 3,584 bytes in result and OK. The sample also contains an empty file A, a source file and a zero-filled file. Save a separate checkpoint before replacing a disk you want to keep. Changes after the last save live only in the renderer.

## What survives

The font preserves all 32 directory slots, case-sensitive names up to seven characters, lengths and file bytes. Each file can use up to 8,192 bytes within a shared 352-block disk of 67,584 bytes. The font rebuilds block allocations in slot order. Free space, old padding, command history, variables, drafts and jobs are omitted. A successful open gives you a fresh 101-command sheet. No commands run during restore.

[checkpoint.py](../kernel/checkpoint.py) emits TrueType functions 180–191 for directory traversal, encoding, validation and reconstruction. The host moves opaque symbols between outlines and UTF-8 text. A candidate face loads the document, and the host switches faces only after acceptance. A failed open leaves the active disk intact. A font cannot initiate OS file I/O. Saving ordinary editor keystrokes alone will not create a checkpoint.

Native FreeType example from this directory, using two independent processes.

```sh
python3 paper.py --save note.rfcp.txt 'echo hello > note'
python3 paper.py --open note.rfcp.txt 'cat note' 'fsck'
```

## RFCP version 1

Keep the UTF-8 file unchanged, without a BOM or trailing newline. Private-use characters may appear as boxes. The checksum detects accidental damage. Anyone with the file can read or alter it.

* U+E120 identifies version 1. Digits 0 through 4095 map to U+E200 through U+F1FF.
* Each of 32 records has seven zero-padded name digits, two length digits, two digits per three bytes of data, and U+E121. Unused slots have zero name and length. Words are little-endian, low digit first, with zero tail padding.
* Start with a = 1 and b = 0. For each record digit d, including 4096 for each record separator, compute a = (a + d + 1) mod 2²⁴ then b = (b + a) mod 2²⁴. Append a and b as two digits each, then U+E122.
* U+E110 starts export and U+E111 continues it. Point zero's y coordinate gives the number of following y coordinates to copy. Import feeds the symbols through the cmap. U+E112 reports final acceptance.

| Tested volume | Files | Logical bytes | UTF-8 bytes |
|---|---:|---:|---:|
| Empty | 0 | 0 | 978 |
| Fragmented | 6 | 12,998 | 26,988 |
| Full | 32 | 67,584 | 136,146 |

## Verification

The cross-process test saves twice, opens in a fresh process, compares every name, length and byte independently, and checks that the document saves identically. The document tests cover all byte values and [17 rejection cases](evidence/rejection.json). See the [full disk](evidence/full.json) and [fragmented disk](evidence/fragmented.json) results.

The four regression suites cover 100 original commands, 44 Linux comparisons, 296 mixed pipelines and 137 filesystem commands. The Qt [8 KiB workload](evidence/long-times.json) recorded ordinary typing medians of 12.15, 11.99 and 6.43 ms. The corresponding 95th percentiles were 26.36, 24.62 and 11.82 ms. These measurements exclude submission and checkpoint time. The Node integration test runs the embedded FreeType WASM with a substitute DOM and compares rendered glyphs against Qt.

With `RISC_RESULTS` unset, `page.py` rebuilds the release page from recorded data and `node test_page.cjs` checks it. The verification launcher writes new timings, checkpoints and a separate demo page under `results/carbon/`. To inspect that page with the Node test, set `RISC_RESULTS` to the absolute directory printed by the launcher.

Use a full clone with Python 3.12, fontTools, Pillow, GCC, Fontconfig, system FreeType, GNU tools, Node 20+ and PyQt5 at /usr/bin/python3. Guest binaries are included. Run from the repository root.

```sh
cd carbon
python3 build.py
python3 page.py
sha256sum -c evidence/SHA256SUMS
# Run fresh tests and generate a separate demo under results/
./verify.sh
# Optional with Playwright and chromium on PATH
python3 test_checkpoint_browser.py
```
