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
