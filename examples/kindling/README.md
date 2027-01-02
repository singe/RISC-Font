# Kindling · v1.50

Open **Kindling** in Neon or launch the same document under Qt.

```sh
copy/with-font python3 copy/editor.py examples/kindling/Kindling.txt
```

Type `cat l.c;` to see the source. The editor has saved it and returned to the shell. Run each command below and wait for the prompt.

```text
cc l.c -o lower;
cat /data/big | ./lower | grep hello > /tmp/result;
status;
stat /tmp/result;
fsck;
```

Expect 0, `result 3584 19` and OK. Use the [manual](../../docs/compiler.md) to create the program yourself. The shell resolves `./lower` to the guest file. The code in [streams.py](../../compiler/streams.py) handles I/O only. Try changing the range or offset in the source and recompiling.

## Reproduce

Run `sh examples/kindling/check.sh` with PyQt5 and Playwright Chromium. Use `NEON_ENGINE=node` for a separate run of the HTML's worker with a minimal DOM. Each phase starts a new process. The drivers compare UTF-8 saves and read the prompt, draft, command and output from pixels. Edit starts with a blank sheet and must reproduce [Kindling.txt](Kindling.txt). Regenerate that fixture with `python3 examples/kindling/workload.py`.

- Edit, compile, run, truncate and repeat, then reopen and compare 8,192 lowercase bytes and 3,584 matching bytes in aligned line groups against native tr and grep.
- Branch from compile, reject syntax, source and image failures, remove the original source and rerun after restart.
- Check length, exit status and the last up to 15 bytes around the buffer boundaries at 0, 1, 127, 128, 129, 255, 256, 257, 8191 and 8192 bytes.
- Run `copy/with-font /usr/bin/python3 examples/kindling/test_edges.py` for full disk replacement, interactive input, signed comparison, unary plus and short circuit checks.

Per-phase JSON in results/kindling records key samples, submission time and cold open time separately. The p95 limit for ordinary keys is 20 ms per phase. Report maxima and counts at or above 20 ms separately. The full pipeline executes on submission and can take seconds.
