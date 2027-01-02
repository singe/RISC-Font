# Testing and performance

[Manual](README.md) · [Maintainer guide](maintenance.md) · [Diagnostics](limits.md)

## Pick the evidence you need

| Question | Check | What it proves |
|---|---|---|
| Can a script resume after process exit? | [Scriptorium](../examples/scriptorium/README.md) | Compare report bytes and statuses, batch replay, bounds and interruption |
| How often does typing exceed the budget? | [Hair Trigger](../examples/hair-trigger/README.md) | 10,000 ordinary keys each in Qt and Neon, including first keys after process exit |
| Does the manual match the interface? | `python3 tools/check_docs.py` | Local links, help signatures, syscall numbers and worked examples |
| Do saved artefacts agree? | [examples/multi-stage/verify.py](../examples/multi-stage/verify.py), [neon/verify.py](../neon/verify.py) | Stored payloads, journals, hashes and reports. No fresh browser launch |
| What did the renderer actually draw? | [Qt pixel harness](../tests/journal/test_restart.py) | The widget's visible dots match expected rows |
| Does the disk survive process exit? | [Tandem](../examples/multi-stage/check.sh), [Kindling](../examples/compiler/check.sh) | New processes open the saved text, exercise the guest and compare documents |
| Where did an older regression originate? | [Carbon tests](../tests/carbon/), [history verifier](../tools/verify_history.py) | Earlier component contracts and release fixtures. Check which font each harness selects |

Each example launcher creates a new ignored `results/<suite>/<run>/` directory. The Qt and browser processes share that directory through `RISC_RESULTS`. Keep the printed path to inspect partial results after a failure. The run records the commit, platform and units. Engine files identify the renderer and font hash. Launchers compare newly saved sheets against the checked-in fixtures.

With `RISC_RESULTS` unset, the example and Neon verifiers check the recorded release data. Set it to the absolute path of a matching run to check fresh output. Missing files fail verification. To return to recorded data, run `unset RISC_RESULTS`.

Install PyQt5 in the interpreter selected for Qt. The browser runs also need Playwright and Chromium. Check the CHROMIUM and QT_PYTHON overrides in each harness.

```sh
unset RISC_RESULTS
python3 tools/check_docs.py
python3 neon/verify.py
python3 examples/multi-stage/verify.py
copy/with-font /usr/bin/python3 tests/journal/test_guide.py
copy/with-font /usr/bin/python3 examples/multi-stage/test_edges.py
copy/with-font /usr/bin/python3 examples/compiler/test_edges.py
sh examples/multi-stage/check.sh
sh examples/compiler/check.sh
```

For Qt alone, run a separate process for each phase in order.

```sh
RISC_RESULTS=$(python3 carbon/run_results.py multi-stage) || exit 1
export RISC_RESULTS
for phase in write read data tmp repeat; do
  copy/with-font /usr/bin/python3 examples/multi-stage/test_restart.py qt "$phase" || exit 1
done
RISC_RESULTS=$(python3 carbon/run_results.py compiler) || exit 1
export RISC_RESULTS
for phase in write read; do
  copy/with-font /usr/bin/python3 examples/compiler/test_restart.py qt "$phase" || exit 1
done
unset RISC_RESULTS
```

## Transfer across process exits

Run `sh examples/bridge/check.sh` for fresh Qt and Chromium runs, or set `NEON_ENGINE=node` for the editor worker with a DOM substitute. See the [release measurements](../examples/bridge/RESULTS.md) and [test guide](../examples/bridge/README.md) for measurement boundaries, the independent disk probe and the original regression suites. A result under node is not browser timing.

## Manual acceptance test

Open [Pipeline.txt](../examples/multi-stage/fixtures/Pipeline.txt). It already has the files and executables. Type each line without Enter.

```text
stat /data/big;
cat /data/big | ./lower | ./grep hello > /tmp/result;
status;
stat /tmp/result;
dd /tmp/result p 0 448;
cat p;
fsck;
```

Expect 8192 bytes and 43 blocks at input, status 0, 3584 bytes and 19 blocks at output, eight matching lines in the sample and OK. Save, quit the process, reopen, truncate the result to seven bytes and rerun the pipeline. This distinguishes recomputation from redisplaying a saved result. For exact bytes use the [workload generator](../examples/multi-stage/workload.py) and [restart harness](../examples/multi-stage/test_restart.py). Size alone would miss wrong case conversion.

For the compiler, [the restart test](../examples/compiler/test_restart.py) removes the inputs and old output after reopening and runs the generated programs again. This catches a loader that relies on the source files still existing.

## Interpret timing reports

Hair Trigger targets 99.99% strictly below 20 ms per renderer. Count every sample at or above 20 ms. Two such samples in 10,000 miss the target. Use summary.json for exact counts and phase files for individual keys and submissions. The timing boundaries and browser stages are described in the [benchmark guide](../examples/hair-trigger/README.md).

Separate ordinary typing from paste, the terminating semicolon, repaint and cold replay. Report sample count, median, p95, maximum and number at or above 20 ms. Include engine version, machine, scale and document. Never infer worst-case latency from p95.

| Recorded Tandem run | Ordinary keys | p95, ms | Maximum, ms | At least 20 ms |
|---|---:|---:|---:|---:|
| Qt pipeline | 104 | 6.38 | 7.94 | 0 |
| Chromium pipeline | 104 | 15.10 | 19.20 | 0 |
| Qt broader workload | 677 | 12.32 | 37.97 | 23 |
| Chromium broader workload | 677 | 16.60 | 39.80 | 11 |

These are [release measurements](../examples/multi-stage/evidence/) for one workload. The broader results rule out a hard 20 ms guarantee. Do not transfer a browser result to another renderer or another font version.

## Continuous integration

[Repository checks](../.github/workflows/checks.yml) runs on pull requests and pushes to main with read access. Each matrix job gets a separate checkout with full history. The build job regenerates the font and the offline page before comparing tracked outputs. The compiler and multi-stage jobs run fresh Qt and Chromium processes on every pull request. Sunday and manual runs also cover all other examples, the Carbon suite, the RV32I toolchain and three Neon browser engines. Only the separate Pages workflow publishes.

Run a single job from a disposable checkout with `bash tools/ci.sh build`, substituting `legacy`, `qt`, `baseline`, an example directory name, `carbon`, `full` or `neon`. Use the workflow's Linux packages and a Python virtual environment with system site packages. The Qt launchers that use /usr/bin/python3 need access to the same fontTools and Pillow packages. For the original terminal, use FreeType 2.13.3 if the system renderer returns 0x62. Set FT_LIBRARY to the library path for render.py.

Download the reports artifact for the job. It contains the command log and evidence files written during that run, including partial results on failure. The compiler and multi-stage reports give ordinary key times in milliseconds under `keys_ms`, with p95, maximum and the count at or above 20 ms under `typing`. Semicolon timings are grouped by command under `submissions`. The write phase records clipboard installation as `paste_ms`. Use `open_seconds` from the read phase for replay. The Qt value measures document loading and the browser value includes file selection through render completion.

## Rollover

Run `sh examples/bridge/groundhog.sh` to drive Qt and Chromium through [the same 1,000-record workload](../examples/bridge/README.md). Each side of each transfer starts a new process. Saved text, key samples, cold opens and generation plots stay in the selected results directory. The CI Qt and compiler jobs run the respective engines separately.

## Foreground reads

Run `sh examples/input/check.sh` and `python3 examples/input/repaint.py`. The [input suite](../examples/input/README.md) compares saved sheets from separate Qt and Chromium processes. It reads the top line from pixels on open, while typing and after submission, then checks the prompt on each recorded line. Qt loads the release TTF directly. `python3 neon/verify.py` compares the embedded bytes with that file. Its shared renderer driver also runs the rollover suite. The diagnostic probe counts CPU block calls in a temporary copy while repeatedly loading old glyphs. The ordinary editor tests use the unmodified release font.

## Fine Editor restart suite

Run `sh examples/fine/check.sh` for Qt and Chromium, or set `NEON_ENGINE=node` to exercise the worker without browser layout. The [15 phases](../examples/fine/README.md) include a restart between choosing a line and replacing it. Two independent reopens of the same failed write verify the unchanged original and the retained draft. A subsequent process retries the write after space is freed. Each phase requires a median under 20 ms for ordinary keys. Saved text, hex output, disk allocation, status and compiler output are checked separately.
