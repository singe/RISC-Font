# First session

[Manual](README.md) · [Shell](shell.md) · [Troubleshooting](limits.md)

## Open a terminal

**Neon.** Download [the self-contained page](../neon/Carbon-Copy-Neon.html) and open it locally with JavaScript and WebAssembly enabled. Select a fresh sheet for the exercises below. The page embeds the matching font and renderer. The [public demo](https://singe.github.io/RISC-Font/) follows deployments from main, so check `uname -a;` before using preview features.

**Linux Qt.** From the repository root, with PyQt5 available to your Python interpreter, run

```sh
./copy/with-font /usr/bin/python3 copy/editor.py copy/Prompts.txt
```

The launcher supplies a temporary Fontconfig setup. The viewer loads the font into a plain text widget and offers Save As with Ctrl+S. For an independent editor, use [RISCFont-v1.50.1.ttf](../copy/RISCFont-v1.50.1.ttf). Use only one version of the family **RISC Font** at a time. Select 40 **pixels**, full native hinting, wrap anywhere and 1× scale. The reference widget is 884 pixels wide. Native support depends on glyph ordering, caching, shaping and hinting. A font picker alone cannot guarantee compatibility.

Open [Prompts.txt](../copy/Prompts.txt) as plain UTF-8. Move to the start with Ctrl+Home, then press End and Left once in the tested Qt widget. You should be beside the top prompt. The paragraph contains invisible characters. Clicking on the visible prompt can land before your history.

## Type your first commands

**Type the final semicolon.** The font draws `$` for a shell command and `>` for a reply. Leave both prompts out of what you type. In Qt, Enter splits the paragraph. Neon can translate Enter to a semicolon. The examples below show separate commands for readability. In Qt, type them consecutively on one line.

```text
uname -a;
echo HeLLo > note;
cat note | lower;
cat note;
stat note;
fsck;
```

Look under the newest command. The pipe prints `hello`. Reading the file again prints `HeLLo` because the pipeline did not overwrite it. The file has six bytes including the newline. Expect `note 6 1` from stat and `OK` from fsck. The final number is the number of allocated blocks.

## Save, exit and prove persistence

1. Finish the last command and wait for rendering to settle. Save a copy as plain UTF-8. In Neon use Save. Preserve the entire paragraph, including the invisible characters. Disable automatic final newlines.
2. Close the editor process. Open the saved text with the same font in a fresh process, or open a fresh instance of the matching Neon page and load the saved file.
3. In Qt position the caret again. Type `cat note;`, then `echo again >> note;cat note;`. The second read should show both lines.
4. Keep the old copy until the new one opens correctly. For another disk, open a fresh blank sheet. Avoid simultaneous documents sharing the same font face.

The persistent object is a **command journal**. It includes data that was typed or pasted, including encoded executables. A new renderer rebuilds the filesystem by executing it again. The display and RAM are generated. A cold open can therefore cost seconds. Treat sheets as executable input. Use trusted documents and keep private data out of sheets you distribute, even if you later issue `rm`.

## Try the supplied disks

| Sheet | Try this | Expect |
|---|---|---|
| [Crossroads](../examples/directory-pipeline/Pipeline.txt) | `stat /data/big;` | 8,192 bytes |
| [Aqueduct](../examples/stream-copy/fixtures/Relay.txt) | `./relay big;` | A descriptor-based copy |
| [Tandem](../examples/multi-stage/fixtures/Pipeline.txt) | `stat /tmp/result;` | `result 3584 19` |
| [Kindling](../examples/kindling/Kindling.txt) | `cc l.c -o lower;` then `stat lower;` | `lower 584 4` |
| [Compile C](../examples/compiler/fixtures/Compiler.txt) | `./a.out \| ./up;` | `HELLO` |

A sheet has **101 ordinary input slots** plus one reserved for [rollover](bridge.md). A nonempty command costs one slot per 29 characters, rounded up, excluding its terminator. Disk free space and remaining input slots are independent. Deleting a file cannot recover used input slots. See [capacity and recovery](limits.md).

## Edit your first file

On a new sheet type `ed note;`. The prompt changes from `$` to `>`. Type `a;red;blue;.;` to append two lines and finish text entry. Type `i 2;green;p;` to see red, green and blue. Save the **sheet** now and close the process. Open that sheet again and type `p;` to verify the unsaved draft. Type `w;q;` to write the **guest file** and quit. At `$` run `cat note;`.

For a program, choose **Fine Editor** in Neon or open [Fine.txt](../examples/fine/Fine.txt) in Qt. Type `p;` then `c 2;`. Enter `:puts("Hello@@Neon")@;`. Use `p;v;` to compare the draft and saved source. Finish with `w;q;cc hi.c;./a.out;` and expect Hello@Neon. See [editor commands](shell.md).

## Save a conversation

Choose **Awaiting Input** in Neon or open [Awaiting.txt](../examples/input/Awaiting.txt) in Qt. The guest is already running. At the first `>` prompt, type `one | two;`. The program echoes the whole line and prints second / INPUT. Save the document and reopen it in a new process. At `>` type `hello;`. Expect hello and done. At `$` type `status;` for 0. Try `./ask;:;eof;status;` for an empty line followed by end of input and status 2. See [input controls](shell.md).
