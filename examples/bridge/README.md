# Carbon Bridge · v1.46

Open [Bridge.txt](fixtures/Bridge.txt) in [Neon](../../neon/Carbon-Copy-Neon.html) or use the Qt launcher from the repository root.

```sh
copy/with-font /usr/bin/python3 copy/editor.py examples/bridge/fixtures/Bridge.txt
```

The imported disk contains two files named a, C source, an executable and empty entries. Type `/bin/a.out;status;` for hello and 7. See [disk checkpoints](../../docs/bridge.md) for making your own transfer and its size limit.

[Release measurements](RESULTS.md)

## Reproduce

```sh
sh examples/bridge/check.sh
NEON_ENGINE=node sh examples/bridge/check.sh
sh examples/bridge/regressions.sh
```

The default uses Qt plus Playwright Chromium. Set CHROMIUM to override the browser executable. The second command uses Node 22+ with the editor script and worker extracted directly from the release HTML, a DOM substitute and in-memory canvas pixels. It measures input handling and rendering without browser layout, clipboard UI or screen refresh. Each phase launches an independent process. The third command runs the historical contracts against Copy146 with current journal shaping and directory listing expectations.

Pass scenario names to check.sh for a subset. The tree, empty, full and nonzero scenarios each export, restore, modify or verify, save and reopen. The test compares the resulting documents across engines. Nonzero fills all 352 blocks with 32 equal files from the existing cabinet workload. A diagnostic copy of the font exposes every physical block after restore and the test compares each file with the independent expected bytes. The live, truncated, corrupt and overflow tests verify failure and prompt recovery. Only trusted test documents belong in this harness.
