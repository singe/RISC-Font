# Shell and scripts

[Manual](README.md) · [Command reference](commands.md) · [System calls](syscalls.md)

## Command lines

Use printable ASCII, ordinary spaces and one terminating semicolon per command. The sheet accepts up to 128 command characters before the terminator. Keep simple paths and arguments unquoted when using filesystem commands. Several front ends share the prompt. The firmware lexer, the disk device and the loader each have their own grammar.

```text
mkdir data;mkdir tmp;
echo Hello > /data/msg;
echo world >> /data/msg;
cat /data/msg | lower | grep hello > /tmp/hit;
status;cat /tmp/hit;
```

`>` replaces, `>>` appends and `<` supplies input. Put input redirection on the first stage and output redirection on the last. A pipeline holds at most three commands. Its final stage determines the normal exit status. Use `status;` immediately, before another command changes it. In the script lexer, `$?` expands to the preceding status.

The fast parser in [shell.c](../kernel/shell.c) walks the input in `transcript`, splits redirects in `parse_stage` and calls `dispatch`. Quotes, dollar expansion, backslashes, ampersands and a double pipe can select `script_run`. That parser supports scalar expansion, quoting and conditional execution. The editor has already framed the input before this parser runs. A literal semicolon still submits a command inside a quoted draft.

```text
set who Ada;echo "Hello $who";
false || echo recovered;
true && echo ready;
```

There are two ordinary variable slots. Names fit seven bytes and values fit 23 plus a NUL. The script lexer supports `$name` and `${name}`. Expansion protects spaces and metacharacters from another split. For the directory state use the exact forms `pwd;`, `echo $PWD;`, `echo $PATH;` and `export PATH=/bin:/tools;`. PATH is a separate 64-byte search string. Do not assume general environment-variable export, globbing, command substitution, background processes or a host shell.

## Scriptorium · a saved report

Choose **Scriptorium** in Neon or open [Scriptorium.txt](../examples/scriptorium/Scriptorium.txt) with the matching font in Qt. Inspect the file with `cat report;`. The sheet has 8,192 bytes in `/data/big`. Run the following at `$`, waiting for PAUSED before each resume. You can save and reopen at any pause.

```text
source -s report /data/big out;
resume;
resume;
resume;
status;
cat out;
```

Expect status 0 and `matches 64`. The pipeline streams the entire input through the ordinary shell and writes 3,584 bytes to `hits`. The loop counts records in that file. Use disposable names for `hits` and the report destination. The script clears `hits` before the pipeline because a short redirect cannot replace an existing file larger than 1,524 bytes. On the first run the scratch file may be absent. The pipeline sets the status tested by the branch.

To write it yourself on a fresh sheet, type `ed report;a;`. At `>`, enter each of the following lines followed by a semicolon. Finish with `.;w;q;`.

```text
truncate hits 0
cat $1 | lower | grep hello > hits
if fail
echo missing > $2
exit 7
fi
let n 0
while read hits
add n 1
done
echo matches $n > $2
```

Try `echo HELLO > x;source -s report x out;status;cat out;` for 0 and `matches 1`. Try `source -s report none out;status;cat out;` for 7 and `missing`. The script uses that message for any pipeline failure.

### Language and limits

- `source -s FILE [A B]` starts a fresh copy. `batch -s FILE [A B]` saves the program and returns JOB READY. Type `resume;` to begin. `batch -s - [A B]` reuses the saved text with fresh arguments, even after a file edit. Data files are read when the command runs. The two legacy forms without `-s` keep their own rules and snapshot.
- Use one space between arguments. Paths and arguments accept ASCII letters, digits, dot, slash, hyphen and underscore. Use `$1` and `$2` in commands. A missing argument used on an executed line is an error. Single quotes and backslash protect literal dollars. Double quotes permit expansion. The ordinary shell parses the resulting command, including its own variables and quoting.
- Save one statement per line. The interpreter accepts 384 bytes of printable ASCII and LF. Fine Editor can author 256 bytes. Each source line and its expansion must fit 128 characters. Use exact lowercase control words at column one. Use separate blocks, with no nesting.
- `let n 0`, `add n 1` and `sub n 1` operate on a single counter that starts at zero. Operands have one to four decimal digits. Results outside 0–9999 stop with SCRIPT ERR and status 2. Read the counter as `$n`.
- `if ok` tests for zero and `if fail` tests for nonzero. End with `fi`, optionally placing `else` between the branches. `$?` gives the preceding status. Control statements and arithmetic preserve it. `exit N` returns 0–255. Falling off the end returns the latest status. Only the first three screen rows of the last command are shown. Redirect larger output.
- End `while n`, `while true` or `while read FILE` with `done`. The first repeats while the counter is nonzero. The file loop advances over one LF-delimited record per iteration, including an unterminated final record. Keep the input stable. The loop exposes no record variable.
- Each submission runs at most 64 steps. Skipped lines, loop tests and additional 128-byte scans of long records consume steps. The font can pause earlier to reserve space for streaming. After 512 steps unfinished work stops with STEP LIMIT and status 124. The same error applies if a command exhausts the available continuation glyphs.
- At PAUSED or JOB READY use `resume;` or `cancel;`. Cancellation returns 130. Completed writes survive cancellation, a later failure or a limit. Save the whole document to preserve a job. Leave room in the sheet for these commands. Finish or cancel before `roll;`. Avoid interactive programs, editor commands, checkpoints and nested jobs in scripts.

To test interruption, type `ed spin;a;echo kept > mark;while true;done;.;w;q;source -s spin;`. At PAUSED save and reopen, then type `cancel;status;cat mark;`. Expect CANCELLED, 130 and `kept`.

## Which program am I calling?

| Spelling | Meaning |
|---|---|
| `commands;` or `help;` | Grouped guide built into the font |
| `programs;` | ROM catalogue and loaded images, followed by the guide |
| `ls -l;` | Directory entries, including disk executables |
| `wc f;` | Shell utility |
| `run wc f;` | Explicit ROM application |
| `load args;args one two;` | Install a bundled image into a named bank, then call it |
| `./lower;` or `/bin/lower;` | Execute a file with its execute bit set |
| `cat f \| lower;` | Use the resident lowercase filter |
| `cat f \| ./lower;` | Use the disk image in a scheduled stage |

Use `help grep;` or `grep -h;` alone. Help is intercepted before normal dispatch. For a disk executable, usage options belong to the application. In pipelines use explicit paths for disk programs. For a standalone program, try `mkdir bin;mv vowels bin;export PATH=/bin;vowels hello;` on a sheet containing the executable. Builtins retain priority over colliding bare names. The absolute path removes ambiguity.

## Three ways work can pause

- A **batch job** is explicit shell state. Create one with `write go echo ready;batch go;`. Expect `JOB READY`. Type `resume;` until it completes. A pipeline can need a parse step followed by separate stage steps. `batch -;` reuses the snapshot. `cancel;` stops remaining work with status 130. Prior effects stand.
- A **streaming task** sleeps when a pipe is empty or full. Another task runs automatically. See [scheduling](scheduler.md).
- A **glyph continuation** suspends the entire machine so the renderer can run another bounded unit of hinting. This is automatic too. See [kernel execution](kernel.md).

`source FILE;` interprets guest script text directly. A batch snapshots up to 384 non-NUL ASCII bytes. It uses the saved-job interpreter and a small saved pipe, so do not assume the streaming path's large-file limits. While a job is pending, the guest accepts resume or cancel and can report `JOB BUSY`. See `batch_start`, `job_prepare`, `job_stage`, `resume_job` and `pending_control` in [shell.c](../kernel/shell.c).

## Pick the right data path

For large data use [streaming stages](scheduler.md) or [descriptors](syscalls.md). A tool that collects its entire input can reach the 1,524-byte boundary while the file itself is valid. `stat` reports logical length. `df` reports volume use. `fsck` checks allocation consistency. To inspect the start of a large text file use `dd /data/big p 0 128;cat p;` when at least 128 bytes exist. A display clipped to 48 output rows does not establish that a file was truncated.

## Reply to a foreground program

Launch an executable from disk, for example `./ask;`. At **INPUT** the next submission goes directly to the waiting program. Read the live prompt at the top. `>` means the program is waiting for a reply. `$` means the shell is ready for a command. Type only the text after the prompt. The history keeps the prompt that received each line, even after the program exits. The shell does no expansion, quoting, redirection or pipeline parsing on that text. The font appends LF. This includes lines that look like commands.

| Type at INPUT | Effect |
|---|---|
| `one \| two;` | One line containing the literal pipe and spaces |
| `:;` | One LF, an empty line |
| `eof;` | End of input through program exit, even on repeated reads |
| `cancel;` | Abandon the program immediately and return to the shell with status 130 |
| `:cancel;` | Send the word cancel as data |
| `::start;` | Send a line beginning with a colon |
| `:a@b@@c;` | Send a;b@c followed by LF |
| `roll;` or `snap;` | Refuse the transfer and stay blocked. Prefix with a colon to send either word. |

In quoted input (a leading colon), a single @ represents the submission delimiter and @@ represents one @. In plain input @ stays literal. Each submission is limited to 128 printable ASCII characters including the optional colon. A bare semicolon is an empty command in the editor grammar, so use `:;` for an empty answer.

Save just after a semicolon, close the entire process and open that same UTF-8 sheet in a fresh process. The font replays the launch and completed replies up to the outstanding read. Answer only the current prompt. Replaying a document rebuilds the disk, so retain only trusted sheets. The disk-only snapshot format cannot represent a suspended reader. Leave enough ordinary slots for answers and cancellation. If they run out, return to a saved pre-launch sheet and roll over there.

## Fine Editor

Type `ed FILE;` at `$` to edit a file in the font. Use a relative or absolute path. A missing file starts an empty buffer and takes no directory entry until you write it. The top prompt changes to `>`. The editor starts in command mode. Each entry below includes its submission terminator.

| Entry | Effect |
|---|---|
| `p;` | Print the current buffer. |
| `v;` | View the saved file without changing the buffer. |
| `a;` | Append lines until a standalone `.;`. |
| `i 2;` | Insert the next line before line 2. |
| `c 2;` | Replace line 2 with the next line. |
| `d 2;` | Delete line 2. Lines are numbered from 1. |
| `w;` | Write the buffer and stay in the editor. A successful write clears the execute bit. |
| `q;` | Quit if clean. A dirty buffer stays open. |
| `Q;` | Discard unsaved changes and quit. |
| `cancel;` | Abandon the edit from any mode with status 130. `eof;` discards and returns 0. |

During text entry use `:;` for a blank line, `:.;` for a literal dot and `:cancel;` to store the word cancel. A standalone dot also cancels a pending insert or change. Type quotes and shell punctuation directly. Only a leading colon enables the foreground escapes. For example, `:puts("a@@b")@;` stores `puts("a@b");` followed by LF. Bare @ is literal without the colon. Prefix reserved words such as `roll` and `snap` with a colon to store them.

The buffer holds **256 bytes including LF**, at most 32 lines of up to 128 printable ASCII characters. Each submission has a 128-character limit including escape characters. Untouched final lines keep a missing LF. New lines end with LF. Appending after an unterminated line also inserts the missing separator. An over-limit edit leaves the previous buffer intact. End text entry with `.;` before issuing more commands.

### Recover a failed save

If you see **DISK FULL - BUFFER KEPT**, compare `p;` and `v;`. Save the whole sheet to preserve the draft across process restarts. After an allocation failure only, `rm spare;` removes another file named spare immediately. Use it only on an expendable file. Even `Q;` cannot undo that removal. The open file is protected, including through an alias. Retry `w;`, then `q;fsck;`.

The font stages edits in memory and checks free blocks and directory capacity before writing. No temporary disk file is needed. Reserve journal slots for the retry and quit. A full journal and a full disk are different conditions. Disk-only rollover cannot carry an open editor. See [capacity](limits.md).
