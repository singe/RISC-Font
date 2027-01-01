# Filesystem and block device

[Manual](README.md) · [Shell](shell.md) · [System calls](syscalls.md) · [Persistence](font-io.md)

The active volume lives in TrueType points. A fresh renderer can use a [Carbon Bridge image](bridge.md) followed by new commands or replay the original journal. A host file called `result` will never appear merely because a guest command redirected output there.

## Namespace

[dirs.py](../kernel/dirs.py) gives each entry a parent link and kind in parallel arrays. A virtual root one record before DIRECTORY uses offset zero. Zero-filled storage therefore starts at /. A directory consumes one of 32 records. Parent links allow the same name under different directories. A separate executable flag is managed by [aout.py](../kernel/aout.py).

An absolute path starts at root, a relative path at CWD. A component fits seven bytes plus NUL. Use `.` and `..` to refer to the current directory and its parent. A standalone bare program can be found by walking the colon-separated PATH. A slash selects an explicit location. Keep PATH within 64 bytes. The 128-byte path ABI does not extend the 128-character command line.

Two routes converge on these records.

- [paths.py](../kernel/paths.py) classifies shell operands before execution. Short private aliases 1–8 allow the old guest name scanner to address resolved records. The side mapping survives a yield. Header substitution leaves block numbers intact. When adding a utility, specify which arguments are files. A grep pattern containing a slash is still a pattern.
- [file_find.S](../kernel/file_find.S) sends a C path including its NUL through the [path port](../kernel/pathport.py) starting at 0x24000. Lookup or create returns a one-based record number, with zero for failure. Record index i, starting at zero, gives guest address 0x10000 + 1536 × i.

## On-volume layout

[kernel/disk.py](../kernel/disk.py) uses 56 points per record at 60900 + 56 × i.

| Offset | Field |
|---|---|
| 0–7 | Name, first byte zero for a free entry |
| 8–11 | Logical byte length |
| 12 | Number of allocated blocks |
| 13–55 | 43 direct physical block numbers, zero unmapped |

Each block holds 192 bytes packed three per point. IDs 1–192 begin at point 14000 and IDs 193–352 at 50600. For byte offset 400, select direct entry 2, then byte 16 of its block, point 5 and lane 1, counting from zero. No linked-list walk is required.

The volume has 67,584 bytes before per-file rounding. An 8,192-byte file consumes 43 blocks, leaving 64 bytes unused in the last one. The example result of 3,584 bytes consumes 19 blocks. `df;` counts allocated capacity while `stat` reports length and block count. Empty entries can exhaust directory space with free bytes remaining.

## Why multiple file limits?

The guest record has a 12-byte header and 1,524 directly addressed bytes. A descriptor keeps the record pointer. `fd_read` and `fd_write` rebind 0x20000 and 0x22000 on each operation so the entire 8 KiB file is accessible. In a stage, `stage_delegate` restores the prior mappings after the call. A cached pointer into a window could read a different file after another operation.

Use `cp` for a full file. `dd` copies a bounded exact range of up to 1,524 bytes. The source of `append` must fit the short view. Use streaming filters for longer inputs.

## Consistency and recovery

The free stack follows the directory. USED separates allocations from the free suffix. An untouched zero stack cell denotes its original index plus one. The dirty-record path keeps a shadow and uses it on allocation failure during close. This local recovery does not undo a whole script or restore every overwritten destination.

`fsck;` audits sizes, counts, ownership, duplicate and out-of-range block IDs, USED and the free suffix. `OK` says nothing about expected contents. Compare actual bytes with `cmp` and check the expected length. For `BAD FS`, preserve a copy of the journal and replay successively shorter prefixes in a new face to isolate the first bad operation.

## Appending a text record

`appendln FILE TEXT;` appends the literal text and one LF, creating the file if needed. It uses the same path resolver, block allocation check and packed byte writer as `append`. The line is bounded by the 128-character command budget. Spaces in the text are data. The standalone command accepts a destination up to 8,192 bytes after the append. A failed capacity check leaves the old length and data intact. Ordinary shell redirection retains its 1,524-byte staging limit.
