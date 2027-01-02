# Hair Trigger · v1.50.1

Choose **Hair Trigger** in Neon, or open [Typing.txt](Typing.txt) in Qt.

```sh
copy/with-font python3 copy/editor.py examples/hair-trigger/Typing.txt
```

Type `cat f | lower;` and expect `hair trigger`. Save the sheet and quit. Reopen with the same font and try `uname -a;`. The file and history come from replay of the saved text.

## Measure 10,000 keys per interface

Run `sh examples/hair-trigger/check.sh` with PyQt5, Fontconfig, FreeType, Playwright and Chromium. The multi-stage CI job runs this suite. Set NEON_ENGINE=node for a separate worker-only comparison. Use a fresh results directory for every run.

Each interface starts ten independent processes. Five pairs of processes each write a file, save, exit and reopen. The second process verifies the previous file and types another 1,000 keys on the same sheet. The tests vary wrap boundaries, exercise full 128-character lines, check prompts, read output pixels, verify the serialized document and compare saves across renderers. No ordinary keys are dropped, including the first key after restart. Submission and cold open times have separate fields.

The target is at least 9,999 of 10,000 ordinary keys strictly below 20 ms in each interface. The report shows the exact count, target flag, maximum and percentiles. A p99 of 20 ms or higher fails the regression check. Passing that check alone does not establish the target.

Qt times QTest delivery through event processing. Chromium measures keydown through the rendered event and a caret geometry read. This covers the application up to layout. It excludes physical display refresh. The Chromium stages array includes submissions, in command order. Each row contains input-to-dispatch time, worker layout time, remaining round trip, main-thread completion time and the number of changed lines. Durations are in milliseconds. The remaining round trip includes scheduling, copying and messaging. Browser timer precision can cause small rounding differences.

See [font I/O](../../docs/font-io.md) and [testing](../../docs/testing.md).
