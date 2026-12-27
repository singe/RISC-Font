# RISC Font v1.8 Witness

This font makes stale answers visible when the requested input differs from the bytes used by a cached reader. It cannot force the editor to run the guest. Use it for experiments with the read-only echo and grep pipeline.

## Try the collision

On Linux with Fontconfig, native FreeType hinting and python3-pyqt5, run from the repository root.

    witness/with-font /usr/bin/python3 witness/try_qt.py

The launcher sets a stock QPlainTextEdit to 40 px with full hinting. It has no command handler. Use one unwrapped line. Clear it between the first and second examples, then append a semicolon to the second line. Keep the window open throughout.

1. `$echo test 00093 | grep t;` displays TEST 00093 with two solid bars.

![Initial answer](evidence/stage-0.png)

2. `$echo test 00110 | grep t;` can display TEST 00093 again. Look closely at the right end of the first bar. Four missing half-cells flag the mismatch.

![Cached answer with gaps](evidence/stage-1.png)

3. `$echo test 00110 | grep t;;` selects a different reader and displays TEST 00110 in the isolated trial.

![Alternate reader](evidence/stage-2.png)

A blank answer with complete bars means the guest reported no match. Treat broken bars or [STALE] as unusable. The second semicolon is a manual retry and can also fail. Results depend on the renderer, size, caching, line layout and hinting. Small gaps may be hard to see. Text accepts 1–24 printable ASCII characters and the pattern accepts 1–12, excluding pipe and semicolon. Use the exact spacing shown. Search is case sensitive and output uses capitals.

## How the font works

The [v1.7 transport](../parity/README.md) still provides eight twilight partitions, a length mirror and striped erasure correction. The reader pool still has 8 × 12 × 167 entries. GSUB now picks the middle index using (pattern length − 1 + 2 × text length) mod 12. The TrueType reader recovers pattern length using the reconstructed text length. For fixed pattern length this spreads different text lengths over six classes. The old test 5 and test 31 control now selects 53383 and 53717. Same-length collisions remain possible.

Each writer outline draws half a column for each of seven ASCII bits, choosing top or bottom by bit value. The left strip represents text and the right represents the pattern. Function 50 moves points in the reader outline to draw the other halves from the actual reconstructed bytes before the call to guest function 48. Validation failure skips that drawing. A cached reader brings its old halves along with its old output. Current writers still contribute their own shapes even when cached. A disagreement leaves a hole. The font performs no pixel inspection. Only the tests inspect screenshots.

A second semicolon changes the GSUB bank to bank XOR 4 and is consumed before argument assignment. Each reader that runs still calls the same guest once. Reusing a cached bitmap may run it zero times.

## Measurements

The original stress.py and cases.json are unchanged. The Qt5 offscreen runs used one 40 px widget per order. A correct literal-search miss counts as correct. Each order selected 100 different readers. All errors here displayed [STALE]. There were zero retries in this comparison.

| Order | v1.7 correct | v1.8 correct | v1.8 rejected |
|---|---:|---:|---:|
| Fixed | 98 | 97 | 3 |
| Seed 1 | 87 | 91 | 9 |
| Seed 2 | 88 | 90 | 10 |
| Seed 3 | 92 | 94 | 6 |

The three fixed-order failures were multiline entries. Direct uncached FreeType 2.13.3 passed 100/100. The first-load replay in trace.py models cache behavior separately and cannot predict every Qt outcome.

The dedicated test generates 100 pairs of different equal-length strings with identical reader addresses. Each isolated pair starts a fresh process. Both commands and the retry share its widget. All 100 second commands displayed stale answers, all 100 showed gaps and all 100 retries recovered. The screenshots above come from this test.

In one continuous session with the same 200 commands, warm.py simulates typing one extra semicolon only when it measures gaps. Initially 71 were correct, 54 showed [STALE] and 75 were wrong. After 129 retries, 145 were correct, 42 showed [STALE] and 13 were wrong. Every incorrect result in this trial had gaps. The trial deliberately concentrates collisions and does not estimate ordinary usage.

## Reproduce

From this directory with Python 3.10+, fontTools and Pillow for the build and diagnostic scripts, plus the Qt packages above, run the following. The first line is optional because the TTF is checked in. The tests overwrite local evidence files.

    python3 build.py
    ./run.sh evidence/fixed.csv
    for seed in 1 2 3; do ./run.sh "evidence/order-$seed.csv" "$seed"; done
    ./with-font /usr/bin/python3 collision.py
    ./with-font /usr/bin/python3 probe.py
    ./with-font /usr/bin/python3 warm.py
    python3 cold.py
    python3 trace.py
    python3 check.py

## Persistence boundary

Identical input can produce solid bars even when the guest never ran. A file read after a write could therefore look valid while displaying old data. Redrawing a line could also replay a write. Neither terminator establishes exactly-once execution. A future stateful experiment should test identical reads across a state change and count commits independently of repainting before enabling mutations.
