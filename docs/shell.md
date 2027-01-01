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
