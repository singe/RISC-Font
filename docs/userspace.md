# User space and utility dispatch

[Manual](README.md) · [Command reference](commands.md) · [Shell](shell.md) · [Scheduler](scheduler.md)

The prompt presents one command language. Its implementations range from a handful of hint instructions to a user-supplied C image. User space here means programs using a documented interface to guest services. All share the machine's resources and trust boundary. There are no user IDs, processes with isolated address spaces, signals, fork or general dynamic linker.

## Trace a spelling

Try these on a blank sheet.

```text
echo one two > n;
wc n;
run wc n;
load rwc;
rwc n;
```

The input has one newline, two words and eight bytes. The built-in counter and loaded rwc report the three counts. The ROM app prints `8 bytes`. They reach the same disk by different routes.

| Call | Entry | Data path |
|---|---|---|
| wc | [Guest dispatch](../kernel/shell.c), [streamwc](../kernel/streams.S) on the streaming path | Count bytes, line breaks and changes between whitespace and words |
| run wc | [ROM app](../userland/apps/wc.c) | Read through read_file into a 129-byte array, including the terminating NUL |
| rwc after load | [Named image](../userland/named/rwc.c) | [source helper](../userland/named/stream.h) obtains a borrowed view |
| ./wc | [Disk loader](../kernel/aout.py) | Requires an executable file named wc. The program itself decides what to count |

`programs;` describes available ROM and installed image names. `commands;` describes syntax. The guide in [guide.py](../font/guide.py) groups names by use, so a spelling can occur more than once. For example, its loadable wc row does not override the ordinary command's dispatch priority.

## Choosing a pipeline implementation

The dispatcher first checks eligibility. [jobs.S](../kernel/jobs.S) retains a legacy route for classic forms, probes a scheduled plan, and validates all participating stages for extended input. The generated [registry](../kernel/firmware.py) compares exact tokens. An uploaded stage arrives as private token 9 after preflight. Its [argument adapter](../kernel/stage_args.S) passes the remaining text, unlike a resident C task that gets an argv array.

- **Streaming.** The extended guard accepts pump (cat), lower, upper, tally, streamgrep and streamwc. The editor linker adds disk_stage. A disk program must still manage its own memory and instruction cost. [lower.ll](../userland/tasks/lower.ll) maps ASCII in 64-byte chunks. [streamgrep](../kernel/streams.S) builds a longest-prefix table for its literal. On a mismatch it reuses a suffix that is also a valid prefix. The current match length survives each read. A completed matching line can be emitted at its newline.
- **Collect then transform.** [tools.S](../kernel/tools.S) gathers input for head, tail, rev, tac and tr. Even head with a count of zero drains the producer. Many paged C filters use [gather](../userland/tasks/filter.h) and reject totals above 1,524. [fields.c](../userland/tasks/fields.c) uses the space after the input for a column-selection table. Paging its instructions does not enlarge that data buffer.
- **Option-specific implementations.** Follow [filters.S](../kernel/filters.S) for sort, uniq, sed and grep options. Do not infer support for an 8 KiB stream from a successful short invocation with different flags.

## Failures after dispatch

The job verifies stages and checks input/output aliasing before truncation. During execution the file sink continues accepting calls on overflow to let producers terminate. The completion path restores the old length on a failed append. An overwrite can leave a truncated file. For valuable output, write to another name, inspect status, size and bytes, then replace the old copy deliberately.
