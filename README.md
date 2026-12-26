# RISC.ttf v0.5 — a larger runtime and a tiny Unix-like guest environment

A RISC-V command monitor and runtime-programmable computer made from ordinary
TrueType hint instructions, running on stock FreeType. This release adds a
1 KiB executable image, 128-byte command input, a binary-safe guest filesystem,
a numbered descriptor API, a small C runtime and original Unix-style utilities.
The TrueType interpreter remains the CPU. The renderer only transports ASCII
and raw binary bytes, and obtains the display through the hinted glyph.

**Do not install the experimental font system-wide.** Use the supplied
renderer in a test environment. This is a bounded research emulator, not a
security isolation boundary, POSIX implementation or native OS shell.

## Quick start

Extract the archive, enter its project directory, and install FreeType if
needed (macOS: brew install freetype). Set up the Python dependencies:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

The font and all guest binaries are included. No RV32 compiler is needed to run
them. Start the shell with the runtime-loaded wc utility:

    python terminal.py --payload utilities/wc.rfx

    risc> writeln a ONE TWO
    risc> load;exec a
    LOADED
    1 2 8

The utility outputs line, word and byte counts. The 8 bytes include the
newline written by writeln. Use :reset to clear the replay transcript;
:payload PATH changes the raw program image and resets the transcript; :quit
exits. The terminal reads actual hinted pixel contours, not CPU state.

Try the other utilities as direct renders:

    python render.py 'writeln a FIRST;writeln a SECOND;load;exec -n 1 a' --payload utilities/head.rfx
    python render.py 'write a HELLO;load;exec a;status' --payload utilities/stat.rfx
    python render.py 'write a HELLO;load;exec a b;cat b;status' --payload utilities/copy.rfx

The output bitmap is render-output.png (or set --out). The built-in ROM
programs remain available through programs and run NAME, and the small v0.4
RFX4 examples remain in payloads/.

The renderer locates system FreeType; if necessary set FT_LIBRARY to its
absolute dylib/so path. Stock FreeType 2.13.3 under Linux was tested. Mac and
browser engine compatibility are not verified. Optional browser demo:
python -m http.server 8000, then open localhost:8000/demo.html. Its JavaScript
only packs input and payload bytes; a browser may reject or disable these
experimental hints. The direct renderer is the tested route.

## Changes from v0.4

| Resource | v0.4 | v0.5 |
|---|---:|---:|
| Maximum executable image | 192 B | 1,024 B |
| Maximum RFX4 transport | 208 B | 1,040 B |
| Command bytes | 64 | 128 |
| Variable-font axes | 241 | 661 |
| ROM | 6 KiB | 6 KiB |
| Guest RAM | 8 KiB | 8 KiB |
| Files | 2 × 23 B text | 8 × 128 B binary |
| Open file descriptors | None | 4 |
| Guest step cap | 3,072 | 3,584 |
| Runtime execution step cap | 1,024 | 1,536 |
| Runtime decode cache | No | Yes, lazy |
| Bulk image transfer | Guest word-copy loop | Bounded guest-initiated TT copy |
| C argv startup and runtime | No | Yes |

The maximum executable image is **5.33 times** larger, with no larger ROM/RAM
allocation required. The font is approximately 220 kB. The default instruction
budget was increased only after explicit tests on stock FreeType.

## Shell commands

| Command | Behavior |
|---|---|
| echo TEXT | Print text |
| sum N | Sum 1..N (0..9) |
| set NAME VALUE / get NAME | Two variables, 1–7-byte names, 23-byte values |
| write NAME TEXT | Create or replace RAM file contents |
| writeln NAME TEXT | Append text plus LF, create if missing |
| cat NAME | Print bytes, adding LF if the file has no trailing LF |
| ls / rm NAME | List or delete files |
| programs | List ROM apps (fib wc calc cp) |
| run NAME ARGS | Launch ROM app |
| load | Validate and load the selected runtime image |
| exec ARGS | Invoke loaded runtime app |
| status | Last app or load status |
| help | Command list |

Semicolon and LF delimit commands. Text input is 128 ASCII bytes per replay.
The shell works on the private 8 KiB guest RAM; every glyph render clears it and
replays the transcript. File names are 1–7 bytes without spaces, and each file
has 0–128 bytes of binary data. The v1 text-oriented callbacks remain compatible
but text utilities stop at embedded NUL; use the new descriptor API for
binary-safe operations. ROM wc is still the v0.3 byte-counting app; ROM cp is
text-oriented. The runtime wc and copy utilities are separate programs.

## Larger runtime transport and load

RFX4 is unchanged, with four little-endian uint32 header fields (magic RFX4,
padded image length, executable text length, entry offset) followed by a flat
RV32I ILP32 program linked at 0x2800. The v0.5 max image size is 1,024 bytes.
Size and entry fields are aligned to four bytes; text is contiguous from the
base, entry within text. Header and transport length must agree. The app linker
rejects allocated writable globals/BSS; all mutable local state lives on the
stack or in the guest services. A v0.4-compatible fixed-base image can be loaded
if it uses the stable guest API and no obsolete direct MMIO addresses.

The 128-byte ASCII transcript is packed into 64 F2DOT14 coordinates. Payload
bytes are packed as 7 bytes in 4 coordinates, each holding 14 bits. The 1,040
byte transport needs 149 groups, 596 coordinates, plus one length coordinate,
for a total of 661 axes. The host does not read or interpret RFX4 headers.
GETVARIATION in the TrueType glyph unpacks those bytes into the virtual input
device. The guest firmware validates the image and issues a bounded copy
request to the virtual DMA register. A TT function performs the copy inside
the interpreter, from the input device into the fixed open RAM window. It
requires a ROM PC, aligned legal length, unsealed window, and exact input
length. It cannot copy into arbitrary guest or host addresses.

The firmware seals the executable window with its verified text length then
invokes the actual guest entry pointer using JALR. On the first fetch of each
RAM instruction, the TT decoder extracts fields from raw bytes and dispatches
the VM opcode. A 256-record lazy cache stores those fields in TT storage.
Repeated fetches use the record until the window is reopened/sealed; every
gate write and glyph boot invalidates the cache. The host never generates
cache records for the runtime program. Cache storage is inaccessible to guest
memory instructions. Immutable ROM still uses mechanically predecoded records
from its build, not pre-executed code.

## Runtime and guest descriptor ABI

The v1 prefix of api.h remains unchanged, including version=1, putc, puts,
putu (0..65535 decimal), read_file and write_file. The appended fs_version=2
field, followed by syscall(number,a,b,c), identifies the new guest extension.
Use this extension only on v0.5 or later; it is not present in v0.4. The new
syscall entry is a guest-to-guest indirect C call, **not ECALL**, and the
firmware implements it using ordinary emulated RV32I instructions. There is
no host syscall forwarding.

| Number | Name | Arguments | Returns |
|---|---|---|---|
| 1 | RS_OPEN | name pointer, flags, 0 | fd 3..6 or -1 |
| 2 | RS_READ | fd, buffer pointer, byte count | bytes read; 0 EOF; -1 error |
| 3 | RS_WRITE | fd, buffer pointer, byte count | bytes written or -1 |
| 4 | RS_CLOSE | fd, 0, 0 | 0 or -1 |
| 5 | RS_SEEK | fd, signed offset, whence | new absolute position or -1 |
| 6 | RS_UNLINK | name pointer, 0, 0 | 0 or -1 |
| 7 | RS_SIZE | fd, 0, 0 | file size or -1 |

Flags: RDONLY=0, WRONLY=1, RDWR=2, CREAT=0x100, TRUNC=0x200. Read/write mode is
enforced. Seek supports SET/CUR/END (0/1/2) only within the existing data.
Writes that would exceed the file limit fail without partial writes.
Unlink fails when the file is open. Descriptors are reset before and after
each application invocation; no file state is discarded on application return.
FDs 1 and 2 send bytes to the guest UART; FD 0 has no stdin support. A single
write to either UART fd is limited to 128 bytes. No pipes, directories,
permission model, heap, malloc, exceptions, general libc, OS processes or ECALL.
Guest pointer arguments are trusted; these services are not a security sandbox.

The SDK provides minicrt.h, minicrt.c and crt0.c. The runtime supplies
memcpy, memset, strlen, strcmp, memcmp, a bounded unsigned decimal parser
r_uint, and r_open/r_read/r_write/r_close/r_seek/r_unlink/r_size wrappers.
crt0.c converts the shell argument string to argc/argv in private guest stack
storage, supporting up to seven space-separated user arguments plus argv[0]
("risc"), no quotes or environment. The app's main is context-based
risc_main(api,argc,argv), rather than POSIX main with global libc state.

Example new app (save as myapp.c in the project directory):

```c
#include "minicrt.h"
int risc_main(const struct RiscAPI *api, int argc, char **argv) {
    if (argc != 2) return 2;
    int fd = r_open(api, argv[1], R_O_RDONLY);
    if (fd < 0) return 1;
    int n = r_size(api, fd);
    r_close(api, fd);
    if (n < 0) return 1;
    api->putu((u32)n);
    api->putc('\n');
    return 0;
}
```

Compile and link without touching the font:

    python rfxpack.py --crt --source myapp.c --output myapp.rfx --keep-elf myapp.elf
    python render.py 'write a HELLO;load;exec a;status' --payload myapp.rfx

The development packer extracts allocated sections from independently linked
RV32I ELF. The optional --crt flag links the two startup/runtime translation
units and removes unused sections. The guest loader itself loads only the flat
RFX4 image, not an ELF. Direct APP_ENTRY programs using only api.h can be
compiled without --crt as before.

## Original Unix-style utilities

| Runtime image | RFX4 size | Behavior |
|---|---:|---|
| utilities/wc.rfx | 616 B | lines, words and bytes from one file |
| utilities/head.rfx | 764 B | head [-n N] FILE (default 10 lines) |
| utilities/stat.rfx | 456 B | file size in bytes |
| utilities/copy.rfx | 540 B | binary-safe copy to destination |
| utilities/crtcheck.rfx | 860 B | argc/argv, memory and string runtime self-test |

These are small original implementations, not GNU/BusyBox ports. The source,
ELF and RFX4 files are included. Each is significantly larger than v0.4's
image limit. RFX4 v1-style payloads (hello, sum, save, read) are also included.
For toolchain rebuilds use Clang 19.1.7 and LLD or compatible RISC-V tools;
RV_CLANG and RV_LLD select executable paths.

    for name in wc head stat copy crtcheck; do
      python rfxpack.py --crt --source utilities/$name.c --output utilities/$name.rfx --keep-elf utilities/$name.elf
    done

    ./build_guest.sh
    python build_font.py

Rebuilding the firmware/font is needed only when changing firmware or TT
generator. The first loop does not rebuild them.

## Guest address map and resource limits

| Addresses | Description |
|---|---|
| 0x0000–0x17ff | ROM, catalogue at 0x1780 |
| 0x1800–0x37ff | 8 KiB RAM, stack grows down from 0x3800 |
| 0x2800–0x2bff | 1 KiB fixed executable image window within RAM |
| 0x4000–0x4080 | Read-only 128-byte ASCII input and NUL |
| 0x4200–0x4203 | Read-only transport length |
| 0x4204–0x4613 | Read-only payload bytes |
| 0x4800 | UART byte store |
| 0x4804 | Execution gate, ROM-origin word store only |
| 0x4808 | Bounded image copy, ROM-origin word store only |

The shipped ROM is 6,088 bytes including catalogue and padding, with 4,296
bytes of firmware and 584 bytes of free space before the catalogue after
the four ROM apps. The ROM and runtime paths share the tested RV32I integer
instruction subset: arithmetic, compare, shift, bitwise, LUI/AUIPC, JAL/JALR,
conditional branches, byte/halfword/word loads/stores, FENCE and EBREAK. No
RVC, M extension, privileged mode or architectural conformance claim. Guest
memory and fetch checks enforce bounded regions and alignment. The sealed
image window is read-only. The exec gate and DMA control require an instruction
PC in ROM, but no user/kernel isolation exists; all programs share guest RAM.

## Tests and benchmark

Run these from the extracted project. verify.py uses a host C compiler
(default gcc; HOST_CC=clang optional) to compile the separate MIT-licensed
mini-rv32ima reference oracle. The production renderer never calls it.

    python verify.py
    python isa_tests.py
    python repack_test.py
    python runtime_tests.py
    python fs_tests.py
    python bench.py

Stock FreeType 2.13.3 on Linux:
- 58 shell/ROM command cases, including 128-byte input; 168 independent ROM
  architectural probes.
- 168 runtime decoder checks across 44 separately compiled images, 24
  payload/validation cases including the 1,024-byte limit and nonzero entry.
- 17 C runtime, utility, filesystem, and descriptor cases, including a
  full-size 128-byte binary file, embedded NUL/high bytes, EOF, eight slots
  and ninth rejected, four descriptors and exhaustion/reuse, access modes,
  unlink, seek, and descriptor cleanup on return.
- 12 runtime fault/budget probes, six same-face payload swaps, ten same-face
  ROM replays, 20 repeated renders; four ROM repack cases.
- Unchanged font SHA-256 across the new runtime and filesystem tests. The
  runtime tests compile fresh images after the original font build.

The cache benchmark builds an otherwise identical font with --no-cache and
executes the same looping RAM image with both fonts. It measures native
FT_Load_Char only; ten warm renders after two discarded warmups, not compiler
time. See bench-results.json and bench-log.txt. In this run the 300-iteration
loop was 5.641 ms cached vs 7.128 ms uncached (1.26x speedup). At 600 iterations
the cached font completed (median 7.045 ms) while uncached hit FreeType's
native 0x8b limit. At 100 iterations the measured difference was small (1.03x). These are local measurements, not universal engine benchmarks.

The shipped total cap is 3,584 steps, and 1,536 runtime-decoded instruction
executions (including cache hits). ROM loop stress tests passed through an
experimental 3,840-step budget; 4,096 and 8,192 hit native FreeType error 0x8b.
The runtime loop draws LIMIT 2800 using the cache. More expensive workloads
may hit native limits earlier. No FreeType protections were disabled. All
test reports and timing measurements are included.

## Remaining constraints and direction

The project has reached the point where independently compiled, conventional
small Unix-style applications can run in the font. It still has a tiny
fixed-base loader, 8 KiB RAM, a 32×4 pixel-text display that clips, one
external program image per replay, no shell pipes or quoted arguments, no
standard POSIX libc, and no persistent guest state between renders. Changing
the external payload resets the transcript; existing guest file state is lost.

The next substantial milestone should tackle replay and state transfer,
larger program/data transport, and real shell composition (multiple loaded
programs, redirection or pipes). To get closer to a real shell, build a
guest-owned session/checkpoint protocol with bounded memory and an ELF or
relocating loader, then experiment with genuine portable utility source
using a freestanding compatibility layer. Do not depend on disabling native
font-engine limits.

## Third-party code

mini-rv32ima.h and LICENSE-mini-rv32ima are retained from v0.4 (Charles
Lohr, MIT) for native differential testing only. The emulator is the
Python-generated standard TrueType program. The original Unix-style utility
implementations and runtime are project source, not copied from existing
utilities.
