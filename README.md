# RISC Font

RISC Font runs a RISC-V shell inside a TrueType font. Type a command ending in `;` and the font draws the result. Save the text document and reopen it to replay the session.

[Open Neon](https://singe.github.io/RISC-Font/) · [Offline HTML](neon/Carbon-Copy-Neon.html) · [First session](docs/getting-started.md) · [System manual](https://singe.github.io/RISC-Font/docs/) · [Markdown](docs/README.md) · [Command reference](docs/commands.md) · [Blog](https://singe.github.io/RISC-Font/blog/)

## v1.51 · Scriptorium

Choose **Scriptorium** in Neon or open [Scriptorium.txt](examples/scriptorium/Scriptorium.txt) in Qt. Type `source -s report /data/big out;`, then `resume;` at each of three pauses. Type `status;cat out;` for 0 and `matches 64`. The [report](docs/shell.md) runs inside the font. Save and reopen at a pause, or use `cancel;` to keep earlier writes and recover the prompt.

## v1.50.1 · Hair Trigger

Choose **Hair Trigger** in Neon or open [Typing.txt](examples/hair-trigger/Typing.txt) in Qt. Type `cat f | lower;`, save and reopen. Expect `hair trigger`. The font now groups screen and writer lookups, counts draft length in binary and assigns columns before expanding bytes. The [10,000-key restart benchmark](examples/hair-trigger/README.md) measures ordinary typing separately from command execution.

## v1.50 · Kindling

Choose **Kindling** in Neon or open [Kindling.txt](examples/kindling/Kindling.txt) in Qt. The sheet contains an edited C file and 8,192 bytes of mixed-case text. Type these commands at `$`.

```text
cat l.c;
cc l.c -o lower;
cat /data/big | ./lower | grep hello > /tmp/result;
stat /tmp/result;
```

Expect `result 3584 19`. The font compiles l.c to RV32I. The shell runs the new file via `./lower`. See [the complete editor session](docs/compiler.md) and [restart tests](examples/kindling/README.md).

## v1.49 · Fine Editor

Choose **Fine Editor** in Neon or open [Fine.txt](examples/fine/Fine.txt) in Qt. At `>` type `p;` to see hi.c. Type `c 2;` then `:puts("Hello@@Neon")@;`. Compare `p;` with `v;` before saving with `w;q;`. At `$` type `cc hi.c;./a.out;` to run the edited program. See [the editor guide](docs/shell.md) and [restart tests](examples/fine/README.md).

## v1.48.1 · Awaiting Input

The top prompt shows who receives your line. At `>` reply to the running program. At `$` enter a shell command. The font draws both symbols.

Select **Awaiting Input** in Neon or open [Awaiting.txt](examples/input/Awaiting.txt) in Qt. A [two-line C guest](examples/input/ask.c) is already waiting. Type `one | two;`, save, exit and reopen. Type `hello;status;`. Expect hello, done and 0. The same font handles suspension and input delivery in both editors. See [input controls](docs/shell.md).

## v1.47 · Groundhog Day

Choose **Groundhog Day** in Neon. Run `roll;` to carry the disk to a fresh sheet. The font draws a checkpoint that you transcribe. Keep the previous file until its successor verifies. See [rollover and recovery](docs/bridge.md) and the [1,000-append test](examples/bridge/README.md).

## Try it

Open Neon and choose **New**. Type `echo Hello > msg;cat msg | lower;` to see `hello`. Choose **Carbon Bridge** to open a [disk checkpoint](docs/bridge.md) without its original commands. Type `/bin/a.out;status;` to run the restored executable. Choose **Compile C** for two smaller compiler examples.

On Linux with PyQt5 and FreeType, open a blank sheet using the [Qt launcher](copy/README.md).

```sh
copy/with-font /usr/bin/python3 copy/editor.py copy/Prompts.txt
```

Press End and then Left once to position the caret. Use trusted sheets because opening one runs its commands in the font.

## Find the code

| Area | Start here |
|---|---|
| Editor and [current font](copy/RISCFont-v1.51.ttf) | [Font build](font/build.py), [commands](font/guide.py), [compiler](compiler/tinycc.py) |
| CPU and firmware | [CPU](cpu/), [TrueType generator](font/build_font.py), [firmware linker](kernel/firmware.py), [utilities](userland/tasks/) |
| Browser | [Neon](neon/README.md), [WebAssembly renderer](layout/README.md) |
| Guest programs | [Examples and saved sessions](examples/README.md), [C programming guide](docs/programming.md) |
| Build and regression tests | [Source map](docs/REPOSITORY.md), [maintainer guide](docs/maintenance.md), [test commands](docs/testing.md) |
| Original CLI and browser terminal | [Terminal guide](docs/terminal.md), [Make targets](Makefile) |

## Earlier releases

Use `git tag --sort=-version:refname` to find a release. To open an older journal with its matching font and tools, check out the tag in a separate directory.

```sh
git worktree add --detach ../risc-tandem 10a6c477c06bb23a8313a7e7fdcbd3418435225a  # v1.44 Tandem
```

See the [release history](docs/HISTORY.md) and [editor research notes](docs/EDITOR-HISTORY.md) for provenance.
