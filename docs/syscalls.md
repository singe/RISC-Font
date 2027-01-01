# System call reference

[Manual](README.md) · [ABI](abi.md) · [Filesystem](filesystem.md) · [Scheduler](scheduler.md)

Call `api->syscall(op, a, b, c)` through the table. The four words arrive in a0–a3. The signed result comes back in a0. Pointers are 32-bit **guest** addresses. Pass zero for unused arguments. Use [minicrt.h](../include/minicrt.h) for typed wrappers. Most errors return −1 without errno.

| ID | Operation | a | b | c | Success |
|---|---|---|---|---|---|
| 1 | RS_OPEN | Path pointer | Flags | — | Descriptor 3–6, position zero |
| 2 | RS_READ | Descriptor | Writable buffer | Requested bytes | Count, zero at EOF for nonzero request |
| 3 | RS_WRITE | Descriptor | Source buffer | Bytes | Count written |
| 4 | RS_CLOSE | Descriptor | — | — | 0, slot released |
| 5 | RS_SEEK | Descriptor | Signed offset cast to u32 | Origin | New position |
| 6 | RS_UNLINK | Path pointer | — | — | 0 |
| 7 | RS_SIZE | Descriptor | — | — | Logical byte length |
| 8 | RS_VIEW | Path or zero for input | Pointer to u32 length | — | Borrowed guest pointer, zero for absent input |
| 9 | RS_ARGS | — | — | — | Protected script argument pointer or zero for ordinary calls |
| 10 | RS_WORKSPACE | — | — | — | Private stage buffer pointer when available |

## Descriptors

Choose one of R_O_RDONLY (0), R_O_WRONLY (1) or R_O_RDWR (2). Optionally OR in R_O_CREAT (0x100) or R_O_TRUNC (0x200). Unknown bits, mode 3 and read-only truncation fail. Creation alone leaves existing contents in place. To append, open for writing and seek to the end.

Seek origins are SET (0), CUR (1) and END (2). The offset must fit −8192 through 8192 and the result must fall between zero and the current length inclusive. Writes advance the cursor and extend the high-water mark. Seeking beyond EOF to create a hole is unsupported. Reads can return fewer bytes than requested. No terminator is supplied. Reject a failed open before using the result.

```c
/* Inside app_main with minicrt.h included */
int fd = r_open(api, "/data/big", R_O_RDONLY);
if (fd < 0) return 1;
unsigned char tail[8];
int pos = r_seek(api, fd, -8, R_SEEK_END);
int n = pos < 0 ? -1 : r_read(api, fd, tail, sizeof tail);
r_close(api, fd);
if (n != 8) return 2;
return r_write(api, R_STDOUT, tail, 8) == 8 ? 0 : 3;
```

Four open-file slots are shared by the guest. Close them promptly. The ordinary application wrapper closes all before and after dispatch. Unlink rejects an open file, active input or redirect target. Use [fs_call](../kernel/shell.c) for mode, descriptor and cursor logic and [the patched routines](../kernel/file_find.S) for current addressing and range checks.

## Stream and pointer lifetimes

- **0** reads the active input. In a scheduled stage a read may yield. An empty open pipe can still deliver data.
- **1** writes to the current sink. A stage can yield inside a write. Check the return value. Avoid assuming a single write will fit every destination.
- **2** uses the UART diagnostic path. Keep diagnostic writes to 128 bytes or less. Ordinary file operations such as seek and close apply only to 3–6.
- **RS_VIEW** returns a short-view pointer and writes the length separately. With a null path the guest consumes the remaining ordinary input. Use RS_READ for pipes and long files. Never retain the borrowed view across a remapping.
- **RS_WORKSPACE** returns up to 2,048 private bytes for a scheduled disk stage. Test `r_workspace(api)` for null and initialise the bytes you use. The same slot may have run earlier work.

[stage_syscall](../kernel/stage.S) handles workspace and pipe-backed stdin/stdout directly. Other operations go through `stage_delegate`, which saves and restores the file-window bindings. Adding a new operation requires checking both dispatchers, [the public enum](../include/api.h) and older callers that test fs_version exactly.

## Trace a read across a block boundary

Suppose descriptor 3 points to /data/big at offset 184. An uploaded stage requests 32 bytes into its private buffer. This exercises more of the system than reading from its pipe.

1. [r_read](../include/minicrt.h) calls the function at API offset 28. The registers contain 2, 3, the buffer address and 32. The scheduler's API table begins at guest address 0x4ab0.
2. [stage_read dispatch](../kernel/stage.S) only intercepts descriptor zero. Descriptor 3 goes through stage_delegate. It saves the bindings at 0x4aa4 and 0x4a98 and enters the firmware at 0x16c4.
3. [fs_call](../kernel/shell.c) checks the descriptor, read mode and remaining length. The [patched address calculation](../kernel/file_find.S) binds the file's header to the read window. The source address becomes 0x20000 + 184.
4. [The block device](../kernel/disk.py) translates the first eight bytes through direct entry zero and the remaining 24 through entry one. The physical block numbers need not be adjacent. The destination is guest memory owned by the caller.
5. The cursor is now 216. The delegate restores both bindings and returns 32 in a0. A subsequent pipe read uses the original callbacks. If this test fails only within a pipeline, inspect the mapping restore before changing the file copying loop.

## One read contract, three sources

`RS_READ` (operation 2) returns a positive byte count, zero at EOF for a positive request, or a negative error. A zero-byte request on a valid readable descriptor returns zero without consuming or waiting. No terminator is added. A pending read has no return value yet.

| Source | No bytes ready | What resumes the call |
|---|---|---|
| Descriptor 3–6 or redirected file | EOF at current end | A new read after seeking or changing the file |
| Pipe on fd 0 | Suspend while a producer is open | Upstream data or close. Drain buffered bytes before EOF. |
| Foreground fd 0 | Preserve the reader and publish INPUT | A submitted line or explicit EOF. Cancellation terminates the call with its process. |

The [resident entry](../kernel/foreground.S) at API offset 28 delegates ordinary operations to 0x16c4. The [stage entry](../kernel/stage.S) still owns scheduled stdin. Both bypass waiting for a zero-length stdin read. A standalone disk launch containing a less-than sign selects ordinary input even inside a quoted argument. Pipelines retain their existing input binding. The terminal does not supply a borrowed RS_VIEW.
