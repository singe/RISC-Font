# Carbon Bridge · v1.46

Open [Bridge.txt](fixtures/Bridge.txt) in [Neon](../../neon/Carbon-Copy-Neon.html) or use the Qt launcher from the repository root.

```sh
copy/with-font /usr/bin/python3 copy/editor.py examples/bridge/fixtures/Bridge.txt
```

The imported disk contains two files named a, C source, an executable and empty entries. Type `/bin/a.out;status;` for hello and 7. See [disk checkpoints](../../docs/bridge.md) for making your own transfer and its size limit.

[Release measurements](RESULTS.md)

## Two compiler generations

The original Bridge.txt remains the Neon demo and the legacy read/reopen fixture. It contains an earlier compiler’s hello executable. The current tree write test compares its visible output with [Tree.txt](fixtures/Tree.txt). Kindling emits a shorter return sequence, so the binary length, data and transfer checksum change. Both snapshots must round-trip exactly and run the same program. When code generation changes, review the tree write diff and refresh Tree.txt from that test. Preserve Bridge.txt for compatibility.

## Reproduce

```sh
sh examples/bridge/check.sh
NEON_ENGINE=node sh examples/bridge/check.sh
sh examples/bridge/regressions.sh
```

The default uses Qt plus Playwright Chromium. Set CHROMIUM to override the browser executable. The second command uses Node 22+ with the editor script and worker extracted directly from the release HTML, a DOM substitute and in-memory canvas pixels. It measures input handling and rendering without browser layout, clipboard UI or screen refresh. Each phase launches an independent process. The third command runs the historical contracts against RISCFont-v1.50.1.ttf with current journal shaping and directory listing expectations.

Pass scenario names to check.sh for a subset. The tree, empty, full and nonzero scenarios each export, restore, modify or verify, save and reopen. The test compares the resulting documents across engines. Nonzero fills all 352 blocks with 32 equal files from the existing cabinet workload. A diagnostic copy of the font exposes every physical block after restore and the test compares each file with the independent expected bytes. The live, truncated, corrupt and overflow tests verify failure and prompt recovery. Only trusted test documents belong in this harness.

## Groundhog Day · v1.47

Run `sh examples/bridge/groundhog.sh` for both Qt and Chromium, or pass individual engines such as `qt`, `chromium` or `node`. Each run uses a fresh results directory. The combined run compares the complete documents after each phase.

The script appends 1,000 zero-based two-digit base-36 numbers using `appendln a XX;`. Each occupies three bytes including LF. To separate throughput from interactive latency, paste up to 69 commands together, type the last append and checks individually, save, exit and reopen before typing `roll;`. Scroll and reread the rendered rows, then transcribe them onto a new blank sheet. The next process checks restore, size and fsck. After 15 transfers repeat three times at unchanged occupancy and require byte-identical successor sheets. The final process reads 25 slices through guest dd and cat and compares all 1,000 displayed records in order. No test code interprets the checkpoint payload.

The median gate applies to ordinary typed keys in each phase. Semicolons, bulk pastes and cold opens are separate. Browser timing runs from keydown through the rendered event and a layout read. Qt uses the widget event loop. Neither measures physical screen refresh.
