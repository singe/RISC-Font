# Application binary interface and RFX4

[Manual](README.md) · [Programming](programming.md) · [System calls](syscalls.md) · [Paging](paging.md)

## Entry and return

The public contract is [api.h](../include/api.h). Use RV32I ILP32 with 32-bit pointers and integers. Entry receives a0 pointing to a const RiscAPI and a1 pointing to the NUL-terminated argument tail. Return an int in a0. Use 0 for success and stay within 0–255. The ordinary `call_app` path masks the result to eight bits. The last stage supplies pipeline status.

Keep sp 16-byte aligned and preserve s0–s11 and sp. Save ra before making another call if you need it later. Arguments and temporaries are caller-saved. Keep all guest pointers local to their invocation. A yield can change the active image. There is no heap allocator.

| Byte offset | Field | Contract |
|---|---|---|
| 0 | version | 1 |
| 4 | putc | Emit one character |
| 8 | puts | Emit NUL-terminated text without an implicit newline |
| 12 | putu | Unsigned decimal, 0–65535 |
| 16 | read_file | Path, destination, capacity including NUL. Returns length or −1 |
| 20 | write_file | Path and NUL-terminated text, replace contents. Returns 0 or −1 |
| 24 | fs_version | 2, retained for exact-version clients |
| 28 | syscall | Integer operation plus three unsigned words, signed result |

The prefix through write_file is stable. Check the extension version before using it. Version 2 alone does not identify large-file support or the stage workspace. Target a known font release.

[crt0.c](../libc/crt0.c) optionally builds argv with `risc` in slot zero and up to seven user arguments. It prefers the protected script spelling from RS_ARGS and decodes quoted bytes. Its 129-byte input copy and nine pointers already consume 165 bytes before alignment and nested calls. Prefer raw entry for a 256-byte scheduled stack.

## Disk image layout

[app.ld](../libc/app.ld) places the entry section first and rejects writable static data and BSS. [tools/rfxpack.py](../tools/rfxpack.py) extracts allocated sections from a linked ELF. The file header is little-endian.

| Offset | Width | Meaning |
|---|---|---|
| 0 | 4 | Literal bytes RFX4 |
| 4 | 4 | Image byte count including padding and read-only data, at most 1024 |
| 8 | 4 | Executable text bytes, positive multiple of four within the image |
| 12 | 4 | Entry offset from image start, aligned to four and strictly below text size |
| 16 | image size | Code at offset zero, then constants and padding |

A 180-byte file has a 164-byte payload. Entry offset zero means PC 0x2800. A file address includes the header, a PC does not. There are no relocations at load time. `--elf` accepts a suitably linked file. The packer rejects overlapping sections and multiple executable regions. A structurally valid image can still contain an unsupported instruction.

## Three loading paths

1. **Disk.** [encode.py](../examples/executables/encode.py) splits Base64 into 96-character pieces. `--hex` uses pkg.hex and may use pkg.2. [aout.py](../kernel/aout.py) decodes wrapped text, up to 3,072 input and 1,040 output bytes. Decoding clears execute permission. Use `chmod +x NAME;` and `./NAME;`. A standalone script can instead begin with `#!/bin/sh` and LF followed by up to 128 ASCII bytes, without positional arguments or nested file execution. See [script example](../examples/executables/README.md).
2. **Named bank.** [upload.py](../kernel/upload.py) accepts `install NAME;`, successive `data HEX;` commands and `commit CHECK;`. Use a lowercase initial letter and up to six further lowercase letters, digits or underscores. Send whole lowercase hex pairs. Starting at zero, update check to (33 × check + byte) modulo 65536 over the whole file. Send four lowercase hex digits. This detects copying mistakes. Use `abort;` to discard staging. Three named banks are available.
3. **Built into the font.** The ROM catalogue contains fixed entries. The attachment builder also supplies images for `load`. Paged C utilities instead implement an internal read/write/argv/scratch calling convention. They cannot be installed by renaming a raw task binary to .rfx.

## Foreground stdin in v1.48

The ABI remains version 1 with filesystem version 2. Existing RFX4 code uses `r_read(api, R_STDIN, buffer, n)` unchanged. A standalone executable resolved from a disk path can suspend at that call. The guest retains its stack, registers, live descriptor cursors and active image. No host pointer crosses the boundary. Ordinary calls with attached input, pipeline callbacks and file descriptors keep their separate sources. The legacy named-image and ROM launch paths do not opt into interactive reads.

A terminal answer is at most 129 bytes including LF. Consume short reads until LF. Handle zero for EOF on a positive request and negatives for failure. A zero-length request returns immediately. Cancellation discards the continuation and supplies status 130 to the shell. Earlier completed writes are retained. See [ask.c](../examples/input/ask.c) and [the read contract](syscalls.md).
