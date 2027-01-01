# v1.48.1 · Awaiting Input

The top prompt shows who receives your line. At `>` reply to the running program. At `$` enter a shell command. The font draws both symbols.

Open [Awaiting.txt](Awaiting.txt) in Neon or use the Qt launcher from the repository root.

```sh
copy/with-font /usr/bin/python3 copy/editor.py examples/input/Awaiting.txt
```

[ask.c](ask.c) is an ordinary RFX4 application. It asks for two lines, reading seven bytes at a time. Run `one | two;`, save, exit, reopen, then type `hello;status;`. Expect echo, done and status 0. It returns 2 on early EOF. For a blank line use `:;`. See [the shell manual](../../docs/shell.md) for quoted controls and cancellation.

## Reproduce

```sh
sh examples/input/build.sh
sh examples/input/check.sh
NEON_ENGINE=node sh examples/input/check.sh
python3 examples/input/repaint.py
```

The first command cross-compiles into results/input-build. The release installer is [ask.txt](ask.txt). Paste it into a blank sheet, then enter `rm pkg.b64;./ask;`. The HTML demo contains that ordinary sheet. Neither editor decodes answers.

The default suite drives Qt and Playwright Chromium. Qt loads the release TTF from disk. Neon embeds the identical bytes, verified by `python3 neon/verify.py`. Both drivers read the live prompt and transcript from rendered pixels. Node runs the shipped editor worker with a substitute DOM. Launch, first answer, second answer and verification each use a fresh process. Other cases branch from saved waits and exercise empty input, sticky EOF, cancellation, quoted control words, maximum length, redirection and pipelines. The two editors must save identical UTF-8 text. Phase medians for typed keys must be below 20 ms. Submits, pastes, cold opens and display refresh are separate.

The final command inserts a counter at the CPU block entry of a temporary diagnostic copy. It replays committed glyphs in reverse group order and reads the display three times at both waits and after exit. No extra CPU blocks may run. The final transcript must contain each answer exactly once.
