# Command reference

[Manual](README.md) · [Shell and scripts](shell.md) · [Executable formats](abi.md)

The tables cover the five groups in [the font guide](../copy/guide.py). Each row links to its implementation or dispatch point. Add a semicolon when typing. Brackets mark optional parts. Uppercase placeholders stand for your own operands. File names have at most seven bytes per component.

For text filters, a final file generally supplies the first stage. Later stages consume their upstream stream. Many utility implementations collect their input first. See [capacity classes](limits.md) before processing a large file. Help describes the supported forms, not the complete option set of a Unix utility.

## Shell and program control

| Name | Usage | Behaviour | Source |
|---|---|---|---|
| `export` | `export PATH=/bin:/tools` | Set the colon-separated executable search list. Use echo $PATH to inspect it. | [dirs.py](../copy/dirs.py) |
| `install` | `install NAME` | Begin a named executable upload. See the legacy protocol in the ABI chapter. | [upload.py](../copy/upload.py) |
| `data` | `data HEX` | Append an even number of lowercase hex digits to the pending upload. | [upload.py](../copy/upload.py) |
| `commit` | `commit CHECK` | Verify a four-digit rolling check and request a named load. | [upload.py](../copy/upload.py) |
| `abort` | `abort` | Discard the pending upload. | [upload.py](../copy/upload.py) |
| `commands` | `commands` | Print the grouped command index. | [guide.py](../copy/guide.py) |
| `help` | `help [NAME]` | Show the index or an individual synopsis. | [guide.py](../copy/guide.py) |
| `programs` | `programs` | List ROM and currently loaded named images above the index. Disk files appear in ls. | [guide.py](../copy/guide.py) |
| `uname` | `uname [-a or -s or -r or -m]` | Print the guest name, release or architecture. Use -a to identify the font. | [guide.py](../copy/guide.py) |
| `echo` | `echo [TEXT]` | Print text and a newline. Exact echo $PWD and echo $PATH use the directory service. | [shell.c](../shell.c) |
| `sum` | `sum DIGIT` | Sum the integers from 1 through a single decimal digit. | [shell.c](../shell.c) |
| `set` | `set NAME VALUE` | Store a scalar in one of two slots. | [shell.c](../shell.c) |
| `get` | `get NAME` | Print a previously stored scalar. | [shell.c](../shell.c) |
| `status` | `status` | Print the previous status and preserve it. | [shell.c](../shell.c) |
| `true` | `true` | Succeed with status 0. | [shell.c](../shell.c) |
| `false` | `false` | Set status 1. | [shell.c](../shell.c) |
| `source` | `source FILE` | Interpret a small ASCII file directly. Nested sourcing is disabled. | [shell.c](../shell.c) |
| `batch` | `batch FILE or batch -` | Snapshot a script for later execution or reuse the saved snapshot. | [shell.c](../shell.c) |
| `resume` | `resume` | Advance an active job by one parser or stage boundary. | [shell.c](../shell.c) |
| `cancel` | `cancel` | Abandon remaining batch work. Already completed effects remain. | [shell.c](../shell.c) |
| `run` | `run NAME [ARGS]` | Search the four ROM records first, then the three named banks. | [shell.c](../shell.c) |
| `load` | `load NAME` | Attach a bundled program by exact name and install it in a named bank. | [shell.c](../shell.c) |
| `unload` | `unload NAME` | Remove a named image from the catalogue. | [shell.c](../shell.c) |
| `exec` | `exec [ARGS] (unnamed image only)` | Invoke the unnamed image. Ordinary disk programs use a path instead. | [shell.c](../shell.c) |

## Files and directories

| Name | Usage | Behaviour | Source |
|---|---|---|---|
| `cc` | `cc FILE.c [-o OUT]` | Compile a C subset into an executable file. Default output is a.out. Preview only. | [tinycc.py](../compiler/tinycc.py) |
| `csrc` | `csrc FILE C-TEXT (@ means ;)` | Write one source fragment with @ standing for semicolon. Preview only. | [aout.py](../copy/aout.py) |
| `mkdir` | `mkdir DIR` | Create a directory entry. | [dirs.py](../copy/dirs.py) |
| `rmdir` | `rmdir DIR` | Remove an eligible empty directory. | [dirs.py](../copy/dirs.py) |
| `pwd` | `pwd` | Print the current directory. Echo $PWD also reads this value. | [dirs.py](../copy/dirs.py) |
| `cd` | `cd [DIR]` | Change the current directory for subsequent commands. | [dirs.py](../copy/dirs.py) |
| `chmod` | `chmod +x or -x FILE` | Set or clear the guest execute bit. There is no user or group model. | [aout.py](../copy/aout.py) |
| `./` | `./FILE [ARGS]` | Execute a disk file by path. Use an explicit path in a pipeline. | [aout.py](../copy/aout.py) |
| `ls` | `ls [-l] [DIR]` | List children. Long form includes mode, name, byte length and block count. | [dirs.py](../copy/dirs.py) |
| `df` | `df` | Print total, allocated and free bytes in the block volume. | [disk.py](../carbon/disk.py) |
| `fsck` | `fsck` | Audit free and allocated block ownership. Does not repair the disk. | [disk.py](../carbon/disk.py) |
| `stat` | `stat FILE` | Print the file name, byte length and number of allocated blocks. | [disk.py](../carbon/disk.py) |
| `du` | `du FILE` | Print allocated bytes, rounded to 192-byte blocks. | [disk.py](../carbon/disk.py) |
| `touch` | `touch FILE` | Create an empty file if absent. There is no timestamp update. | [disk.py](../carbon/disk.py) |
| `rm` | `rm FILE` | Remove a file and release its blocks. | [disk.py](../carbon/disk.py) |
| `mv` | `mv FROM TO` | Rename or change parent without copying file data. Existing target names are rejected. | [disk.py](../carbon/disk.py) |
| `cp` | `cp FROM TO` | Copy data and the execute bit. An existing directory selects a child destination. | [disk.py](../carbon/disk.py) |
| `cmp` | `cmp A B` | Compare file lengths and contents. Identical files report SAME. | [disk.py](../carbon/disk.py) |
| `write` | `write FILE TEXT` | Replace a file with text without a final newline. | [shell.c](../shell.c) |
| `writeln` | `writeln FILE TEXT` | Append text and a final newline, creating the file if needed. | [shell.c](../shell.c) |
| `append` | `append FROM TO` | Append a source of at most 1,524 bytes to a destination up to 8,192 bytes. | [disk.py](../carbon/disk.py) |
| `dd` | `dd FROM TO OFFSET COUNT` | Copy an exact byte range. Offset starts at zero. Count cannot exceed 1,524 or run past EOF. | [disk.py](../carbon/disk.py) |
| `truncate` | `truncate FILE SIZE` | Set length, releasing excess blocks or zero-filling growth. | [disk.py](../carbon/disk.py) |

## Text and pipelines

For grep flags, sed, sort and uniq see [the resident filters](../carbon/filters.S). Decoding base64 and hex is handled by [the disk loader](../copy/aout.py).

| Name | Usage | Behaviour | Source |
|---|---|---|---|
| `cat` | `cat [FILE]` | Stream a file or pass through input. | [pump.ll](../carbon/tasks/pump.ll) |
| `wc` | `wc [FILE]` | Count lines, words and bytes. See run wc for the distinct ROM operation. | [streams.S](../carbon/streams.S) |
| `grep` | `grep [-ivcno] TEXT [FILE]` | Select lines by literal substring. Plain streaming and option-bearing forms have different limits. | [streams.S](../carbon/streams.S) |
| `head` | `head [-n N] [FILE]` | Keep the first lines and drain remaining input. | [tools.S](../carbon/tools.S) |
| `tail` | `tail [-n N] [FILE]` | Keep the last lines. | [tools.S](../carbon/tools.S) |
| `rev` | `rev [FILE]` | Reverse bytes within each line. | [tools.S](../carbon/tools.S) |
| `tac` | `tac [FILE]` | Reverse line order. | [tools.S](../carbon/tools.S) |
| `tr` | `tr FROM TO [FILE]` | Translate a single byte to another byte. | [tools.S](../carbon/tools.S) |
| `sed` | `sed s/OLD/NEW/g [FILE]` | Replace a fixed substring with s/old/new/ or s/old/new/g, or delete matching lines with /text/d. | [filters.S](../carbon/filters.S) |
| `sort` | `sort [-nru] [FILE]` | Order lines with optional numeric, reverse and unique modes. | [filters.S](../carbon/filters.S) |
| `uniq` | `uniq [-cd] [FILE]` | Process adjacent equal lines. Sort first to group nonadjacent duplicates. | [filters.S](../carbon/filters.S) |
| `pump` | `pump FILE` | Pass bytes between scheduler callbacks. | [pump.ll](../carbon/tasks/pump.ll) |
| `lower` | `lower [FILE]` | Convert ASCII uppercase letters to lowercase. | [lower.ll](../carbon/tasks/lower.ll) |
| `upper` | `upper [FILE]` | Convert ASCII lowercase letters to uppercase. | [upper.ll](../carbon/tasks/upper.ll) |
| `tally` | `tally [FILE]` | Print the byte count and sum of unsigned bytes. | [tally.ll](../carbon/tasks/tally.ll) |
| `cut` | `cut -d: -f2 [FILE]` | Extract a selected field. | [cut.c](../carbon/tasks/cut.c) |
| `fields` | `fields [-dX] LIST [FILE]` | Select one-based columns and ranges in input order. Use -dX and -oY for delimiters. | [fields.c](../carbon/tasks/fields.c) |
| `table` | `table [-n] [-l or -u] LIST [FILE]` | Select and format columns. Options include case conversion, numbering and delimiters. | [table.c](../carbon/tasks/table.c) |
| `basename` | `basename PATH` | Extract a final path component as text. | [basename.c](../carbon/tasks/basename.c) |
| `dirname` | `dirname PATH` | Extract a parent path as text. | [dirname.c](../carbon/tasks/dirname.c) |
| `expr` | `expr length WORD` | Evaluate the length of one word. | [expr.c](../carbon/tasks/expr.c) |
| `printf` | `printf FORMAT [ARGS]` | Print a space-free format with %s, %%, backslash-n or backslash-t. | [printf.c](../carbon/tasks/printf.c) |
| `test` | `test A = B` | Return a string-test status. Inspect it with status. | [test.c](../carbon/tasks/test.c) |
| `paste` | `paste -sd, [FILE]` | Join lines serially with the requested delimiter. | [paste.c](../carbon/tasks/paste.c) |
| `nl` | `nl -ba -w1 -s: [FILE]` | Number lines using the supported options. | [nl.c](../carbon/tasks/nl.c) |
| `xargs` | `xargs [FILE]` | Collapse printable words into one echo-style line. Does not spawn commands. | [xargs.c](../carbon/tasks/xargs.c) |
| `fold` | `fold -wN [FILE]` | Wrap lines at a byte width. | [fold.c](../carbon/tasks/fold.c) |
| `strings` | `strings [-N] [FILE]` | Extract printable runs with an optional minimum length. | [strings.c](../carbon/tasks/strings.c) |
| `look` | `look PREFIX [FILE]` | Select lines with a case-sensitive prefix. | [look.c](../carbon/tasks/look.c) |
| `colrm` | `colrm START [END] [FILE]` | Delete a range of columns. | [colrm.c](../carbon/tasks/colrm.c) |
| `expand` | `expand [FILE]` | Expand tabs to spaces. | [expand.c](../carbon/tasks/expand.c) |
| `unexpand` | `unexpand [FILE]` | Convert eligible space runs to tabs. | [unexpand.c](../carbon/tasks/unexpand.c) |
| `unix2dos` | `unix2dos [FILE]` | Convert LF endings to CRLF. | [unix2dos.c](../carbon/tasks/unix2dos.c) |
| `dos2unix` | `dos2unix [FILE]` | Convert CRLF endings to LF. | [dos2unix.c](../carbon/tasks/dos2unix.c) |
| `base32` | `base32 [FILE]` | Encode bytes in base32. | [base32.c](../carbon/tasks/base32.c) |
| `base64` | `base64 [FILE] or base64 -d SRC > DST` | Encode input or use the disk decoder with -d and redirection. | [base64.c](../carbon/tasks/base64.c) |
| `xxd` | `xxd -p [FILE] or xxd -r -p SRC > DST` | Produce plain hex or decode it into a disk file with -r -p. | [xxd.c](../carbon/tasks/xxd.c) |
| `od` | `od -An -tx1 -v [FILE]` | Dump hexadecimal bytes in the supported 16-byte row format. | [od.c](../carbon/tasks/od.c) |

## ROM applications

| Name | Usage | Behaviour | Source |
|---|---|---|---|
| `fib` | `run fib N` | Print the first N Fibonacci values, starting at zero. N is 1 through 15. | [fib.c](../apps/fib.c) |
| `calc` | `run calc 7+3` | Evaluate two unsigned decimal operands joined by + or -. | [calc.c](../apps/calc.c) |
| `wc` | `run wc FILE` | Print a byte count with the word bytes using the small-file helper. | [wc.c](../apps/wc.c) |
| `cp` | `run cp FROM TO` | Copy using the original ROM application and its small buffers. | [cp.c](../apps/cp.c) |

## Loadable applications

Run `load NAME;` first. The table follows the on-screen guide. `run` searches the ROM first, so `run wc` selects the ROM counter even if another wc is loaded. [The attachment builder](../copy/build.py) also embeds `utilities/crtcheck.rfx` as a runtime test.

| Name | Usage | Behaviour | Source |
|---|---|---|---|
| `args` | `args [WORDS]` | Print the length and value of each argument. | [args.c](../named/args.c) |
| `hello` | `hello [TEXT]` | Print HELLO and the argument tail. Return 23. | [hello.c](../payloads/hello.c) |
| `read` | `read FILE` | Read a small file using the text helper. | [read.c](../payloads/read.c) |
| `save` | `save TEXT` | Store the argument tail in note. | [save.c](../payloads/save.c) |
| `cat` | `run cat [FILE]` | Print a file or input using the application runtime. | [cat.c](../utilities/cat.c) |
| `sum` | `run sum DIGIT` | Compute a triangular sum with the separately built image. | [sum.c](../payloads/sum.c) |
| `copy` | `copy FROM TO` | Copy a source to a destination using the application ABI. | [copy.c](../utilities/copy.c) |
| `grep` | `run grep TEXT [FILE]` | Select matching lines with the application image. | [grep.c](../utilities/grep.c) |
| `head` | `run head [-n N] [FILE]` | Print a line prefix with the application image. | [head.c](../utilities/head.c) |
| `stat` | `run stat FILE` | Print a file length using an open descriptor. | [stat.c](../utilities/stat.c) |
| `wc` | `wc [FILE]` | Count lines, words and bytes using the application runtime. | [wc.c](../utilities/wc.c) |
| `rcat` | `rcat [FILE]` | Read through the application buffer-view interface. | [rcat.c](../named/rcat.c) |
| `rgrep` | `rgrep TEXT [FILE]` | Select matching lines using the loaded image. | [rgrep.c](../named/rgrep.c) |
| `rwc` | `rwc [FILE]` | Count lines, words and bytes using the loaded image. | [rwc.c](../named/rwc.c) |
| `rsort` | `rsort [FILE]` | Sort lines using the loaded image. | [rsort.c](../named/rsort.c) |
| `runiq` | `runiq [FILE]` | Collapse adjacent duplicate lines using the loaded image. | [runiq.c](../named/runiq.c) |
| `rtr` | `rtr FROM TO [FILE]` | Translate bytes using the loaded image. | [rtr.c](../named/rtr.c) |
