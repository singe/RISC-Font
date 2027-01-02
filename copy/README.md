# RISC Font v1.51 · *Scriptorium*

Open [Scriptorium.txt](../examples/scriptorium/Scriptorium.txt) and follow the [report exercise](../docs/shell.md). Use `resume;` at each pause or `cancel;` to stop.

The top prompt shows who receives your line. At `>` reply to the running program. At `$` enter a shell command. The font draws both symbols.

[Hair Trigger](../examples/hair-trigger/README.md) · Open [Typing.txt](../examples/hair-trigger/Typing.txt), type `cat f | lower;` and expect `hair trigger`. Save and reopen to replay the journal.

[Fine Editor](../examples/fine/README.md) · Open [Fine.txt](../examples/fine/Fine.txt). Type `p;` to print hi.c, `c 2;` to change line 2, then `:puts("Hello@@Neon")@;`. Save with `w;q;` and run `cc hi.c;./a.out;`.

[Awaiting Input](../examples/input/README.md) · Open [Awaiting.txt](../examples/input/Awaiting.txt) with RISCFont-v1.51.ttf. Answer the first prompt with `one | two;`, save and reopen in a fresh process. Type `hello;status;` for hello, done and 0.

[Groundhog Day](../docs/bridge.md) · Save a completed sheet, type `roll;` and transfer the displayed rows to a fresh process. Keep the old file until its replacement reopens and verifies. Slot 102 is reserved for this command.

[Carbon Bridge](../docs/bridge.md) · Open [Bridge.txt](../examples/bridge/fixtures/Bridge.txt) and run `/bin/a.out;status;` for hello and 7. Use `snap;` to display a small disk as transfer rows.

[In-font C compiler](../examples/compiler/README.md) — try `csrc h.c int main(){puts("Hello")@return 7@};cc h.c;./a.out;status;` or open the [saved compiler sheet](../examples/compiler/fixtures/Compiler.txt).

[Multiple C stages](../examples/multi-stage/README.md) — run `cat /data/big | ./lower | ./grep hello > /tmp/result;` on the [saved Tandem sheet](../examples/multi-stage/fixtures/Pipeline.txt).

[C pipeline stages](../examples/pipeline-stage/README.md) — run `cat /data/big | ./lower | grep hello > /tmp/result;` on the [saved Splice sheet](../examples/pipeline-stage/fixtures/Pipeline.txt).

[8 KiB C copy](../examples/stream-copy/README.md) — run `./relay big;` on the [saved relay sheet](../examples/stream-copy/fixtures/Relay.txt).

[Guest C filesystem ABI](../examples/file-api/README.md) — try `./relay note;` on the [saved C program sheet](../examples/file-api/evidence/relay/qt.txt).

[Cross-directory pipeline](../examples/directory-pipeline/README.md) — run `cat /data/big | lower | grep hello > /tmp/result;` on the [saved 8 KiB sheet](../examples/directory-pipeline/Pipeline.txt).

[Use directories and PATH](../examples/paths/README.md) with `mkdir bin;mv vowels bin;export PATH=/bin;vowels hello;` on the Executable files sheet. The saved [Directory example](../examples/paths/evidence/qt.txt) is ready to run in either editor.

[Run executable files and scripts](../examples/executables/README.md) with `chmod +x` and `./`. The [v1.37 upload format](../examples/upload/README.md) still works.

A UTF-8 text document is now a replayable journal. The TTF rebuilds the filesystem from it when Qt renders the completed sheet in a fresh process. Only the font and one text file are needed. No HTML or runtime plug-in is involved.

## Finding commands

Type `uname -a;` for the guest name, version and architecture. End each command with a literal semicolon. Enter inserts a line break in Qt.

`commands;` and `help;` show the full grouped index. `programs;` starts with the installed programs and includes the index. Some images must be loaded before use. Try `grep -h;`, `help grep;` or `run fib -h;`. These are standalone requests handled by TrueType instructions before guest dispatch. They cannot be piped or redirected. The tag `v1.36.1-carbon-copy` contains the historical build.

## Try the saved disk

1. Use Linux Qt 5 with FreeType. Install RISCFont-v1.51.ttf and select **RISC Font**, 40 pixels, full native hinting. Use a plain text editor with wrap anywhere and an 884-pixel widget width. The tested widget is QPlainTextEdit on Qt 5.15.15, at 1× scaling. Other engines and settings are unverified.
2. In a fresh process open **Pipeline.txt** as UTF-8. Allow time for the first render. You should see the previous filesystem check, the 3,584-byte result and the successful pipeline status.
3. At the beginning of the document, press **End**, then **Left** once. The insertion point should sit beside the top prompt. Clicking on the prompt can put you before the hidden history. When necessary use Ctrl+Home first.
4. Type the commands below. The semicolon submits each command. Keep typing at the same caret. Avoid Enter, which inserts a paragraph break.

```sh
stat big;stat result;fsck;echo kept > note;cat note;
```

5. Save after a semicolon as plain UTF-8, close the entire process, then reopen the newly saved file. Repeat the caret step and type `cat note;`. Expect `kept`. Keep the private-use prompt and display markers intact. Disable automatic text reformatting and trailing newlines. Start **Prompts.txt** in a separate fresh process for a blank disk.

## What is persistent

The document contains commands, including the original data entry, and invisible display markers. It does not contain a separate binary disk image. Qt saves the text exactly as typed. The font cannot insert arbitrary calculated data into the editor buffer. Use trusted sheets since opening one runs its commands inside the font. No host commands are executed by the font.

At a semicolon boundary the OpenType substitution rules emit the entire sequence of input glyphs. In a cold face the TrueType interpreter executes them in order. During later submissions its existing slot checks prevent completed commands from running twice. During a draft, a reverse contextual substitution walks back through prior chunk boundaries. Only the ordinal needed for the display remains, keeping historical execution glyphs out of ordinary typing.

The sheet is append-only and limited to 101 ordinary slots plus one for roll. A command takes at least one slot and another for each additional 29-character chunk. Pipeline.txt uses 70 slots. Save at a completed command boundary. A document reopened mid-draft defers replay until submission. Use one fresh process per sheet to avoid sharing a renderer cache. The rollover transfer has a 47-row limit. The v1.36 RFCP transport remains available separately.

## Verification

See [v1.36.3 restart measurements](../neon/RESULTS-1363.json). The following original measurements describe v1.36.1.

The stock widget received 1,373 ordinary keystrokes and 29 semicolons, including `cat big | lower | grep hello > result;`. The test saved the widget's actual UTF-8 text, exited and opened it in another process. The pre-save and reopened viewports matched byte for byte. The second process checked both lengths and fsck, then wrote and read note and saved again.

A third process reopened that second save. It read the files in sections with the font's dd and cat. The test decoded the displayed pixels into text, using the known line boundaries of the fixture, and compared all 8,192 input bytes and all 3,584 output bytes with the fixture and the C-locale Unix tr and grep reference. The final fsck passed. See evidence/audit-1.json for the hashes.

The timings below measure Qt key dispatch through event processing on the offscreen platform. They exclude physical display latency. Write rows show pipeline completion time in the last column. Read rows show cold open time. The median target applies to ordinary keys. A semicolon executes work and is measured separately.

| Trial | Stage | Keys | Median ms | p95 ms | ≥20 ms | Median submission ms | Pipeline or reopen s |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | write | 1373 | 8.31 | 16.88 | 32 | 478.62 | 4.63 |
| 1 | read | 47 | 12.22 | 40.25 | 4 | 482.63 | 9.29 |
| 2 | write | 1373 | 7.69 | 14.52 | 27 | 430.34 | 3.95 |
| 2 | read | 47 | 7.27 | 21.79 | 3 | 288.42 | 10.49 |
| 3 | write | 1373 | 7.71 | 16.85 | 25 | 442.07 | 4.45 |
| 3 | read | 47 | 17.44 | 60.57 | 10 | 696.14 | 13.85 |

## Optional viewer and reproducibility

When your editor cannot select the required font settings, the included editor.py opens a stock QPlainTextEdit with them. Run `/usr/bin/python3 editor.py Pipeline.txt` on Linux with PyQt5. Press End then Left. Ctrl+S saves a plain text copy. Close the process and pass the new file path on the next launch. No runtime shell, checkpoint codec or key rewriting is implemented in the viewer.

For a full build use the Git bundle. The preceding carbon directory supplies unchanged guest binaries and support modules. Install Python 3, fontTools, Pillow, system FreeType, PyQt5 for /usr/bin/python3, and GNU tools. From the clone run the following.

```sh
cd copy
python3 build.py
sha256sum -c SHA256SUMS
./with-font /usr/bin/python3 test_guide.py
./with-font ./verify.sh
```

The tests save a new Pipeline.txt under `results/copy/` and compare it with the released sheet. Run `python3 report.py` with `RISC_RESULTS` unset to inspect the recorded trials. Trial one places the cursor at the end of the input directly. The test runner also supports positioning with ordinary Qt keyboard navigation in subsequent trials. The audit uses the remaining slots of a separate process and leaves the example unchanged.
