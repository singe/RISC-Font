# RISC.ttf v0.4 — a runtime-programmable computer in a font

A RISC-V command monitor implemented in ordinary TrueType hint instructions.
v0.4 retains the compiler-generated firmware and four ROM applications from
v0.3, while adding a second instruction-fetch path: **a program delivered
as raw bytes at rendering time, copied into guest RAM by the guest firmware,
and decoded and executed by the TrueType interpreter**. The same font can run
new programs without being rebuilt.

This is a bounded emulator research demonstration, not a POSIX shell, sandbox
for untrusted code, or OS shell. Do not install the experimental font system-wide;
use the direct stock FreeType renderer in an isolated test environment.

## Run it

Extract the archive and enter the project directory. Install FreeType if needed
(on macOS, for example, `brew install freetype`), and Python dependencies:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Run a supplied runtime-loaded application:

    python terminal.py --payload payloads/hello.rfx

    risc> load
    LOADED
    risc> exec WORLD
    LOADED
    HELLO WORLD
    risc> status
    LOADED
    HELLO WORLD
    23

The screen is cumulative within a transcript. The shell displays uppercase
bitmap forms of lowercase letters, but actual input and data bytes retain case.

Switch to a different program (this resets the replay transcript):

    risc> :payload payloads/sum.rfx
    risc> load;exec 9;status
    LOADED
    45
    0

Other examples, without the interactive frontend:

    python render.py 'load;exec HELLO;cat note;status' --payload payloads/save.rfx
    python render.py 'write a DATA;load;exec a;status' --payload payloads/read.rfx
    python render.py 'programs;run fib 8'
    python render.py 'load;exec WORLD;status' --payload payloads/hello.rfx

The output bitmap is written to render-output.png, or a path given by --out.
The terminal glyph decoder reads outline geometry; it never accesses registers,
guest memory or implements commands. :reset clears the transcript (retaining the
selected payload); :quit exits. :payload PATH selects a different data file and
clears the transcript to avoid changing the meaning of earlier replayed commands.
The renderer accepts arbitrary bytes up to 208, including invalid images, and
does not parse their contents. The guest loader performs validation.

On Mac, if FreeType is not detected, set FT_LIBRARY to the absolute path of
the installed libfreetype.dylib. The tested platform is Linux, stock FreeType
2.13.3. Mac and browser rendering are not verified. The optional HTML demo
(`python -m http.server 8000`, localhost:8000/demo.html) only packs input bytes
into variable-font axes; it may not work in engines that reject or disable
the required hinting. Use the direct renderer for the tested path.

## What's new

| Capability | v0.3 | v0.4 |
|---|---|---|
| Compiled firmware, ROM catalogue and ABI | Yes | Yes |
| Independently compiled ROM apps | Four | Four |
| Raw executable data input | No | 208 bytes |
| Guest-side image loader | No | Yes |
| Runtime instruction-field decode | No | Yes, in executable RAM |
| Unchanged font runs new apps | No | Yes |
| Execute outside allowed regions | Fault | Fault |
| Guest image write protection | N/A | Sealed executable window |

### Runtime image format: RFX4

A 16-byte little-endian header is followed by a padded flat image linked at
0x2800. This is a minimal custom binary container, not an ELF loader. ELF
processing happens in the development tool; the guest loader sees only bytes.

| Offset | Field | Type |
|---|---|---|
| 0 | Magic, ASCII RFX4 | 4 bytes |
| 4 | Total image length (including padding, excluding header) | uint32 |
| 8 | Executable text length | uint32 |
| 12 | Entry-point offset from 0x2800 | uint32 |
| 16 | Text, optional read-only data, padding | bytes |

All sizes and entry offsets must be aligned to four bytes. Image length is
4–192 bytes, text length is 4–image length, entry offset is inside text.
The transport length must equal header length + declared image length.
The firmware rejects malformed headers and clears the previous loaded-entry
state on load failure. The packer accepts a single contiguous executable
section at the fixed base, plus read-only data; writable application globals,
unresolved symbols and oversized images are rejected. Apps use stack locals
and the guest ABI.

1. The host reads an RFX4 file as bytes. It packs 64 ASCII input bytes into 32
   variation coordinates, and passes one length and one coordinate per payload
   byte (208 coordinates). All 241 coordinates are read by GETVARIATION.
2. The TrueType screen program stores the input and payload in read-only guest
   devices. Input and payload contain no generated TrueType code.
3. The compiled C guest `load` command checks the image header, opens a bounded
   writable window, copies the image word by word, then seals the window with
   the text length.
4. `exec ARGS` performs a guest JALR to the entry, supplying the same guest
   function table and argument pointer as a ROM program.
5. The CPU fetches four bytes from mutable guest memory. The TrueType bytecode
   extracts opcode, register fields, funct3/funct7 and signed immediates. It
   dispatches to one of the fixed ALU/branch/load/store handlers. It does not
   execute or predecode that payload on the host. Only the ROM build uses
   static predecode.
6. The app may call the firmware ABI, perform guest arithmetic and guest memory
   operations, and return a status. Firmware resumes the shell transcript.

## Develop a new application without changing the font

The SDK is api.h, the same v1 guest ABI as v0.3. A minimal independently
compiled C program:

```c
#include "api.h"
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    if (api->version != RISC_API_VERSION) return 99;
    api->puts("MY PROGRAM ");
    api->puts(args);
    api->putc('\n');
    return 42;
}
```

Save as myapp.c in the project directory. Use Clang/LLD with RV32I support
(tested Debian Clang 19.1.7; set RV_CLANG and RV_LLD to the toolchain paths if
necessary).

    python rfxpack.py --source myapp.c --output myapp.rfx --keep-elf myapp.elf
    python render.py 'load;exec TEST;status' --payload myapp.rfx

The same RISC-Font-v04.ttf runs this new program. No font build or guest ROM
link is needed. `rfxpack.py --elf myapp.elf --output myapp.rfx` accepts a
prelinked RV32I ILP32 ELF at 0x2800. The included app.ld linker script can be
used with `--defsym=APP_BASE=0x2800` and `--no-relax`.

The examples (RFX4 image size including header):
- hello (128 bytes): argument output and exit code 23.
- sum (144 bytes): sum one digit, print the result, return 0, or return 2 on error.
- save (64 bytes): write the argument to guest file note.
- read (108 bytes): read and print a named guest file.
All four have source, ELF, and RFX4 files in payloads/. They are not baked
into the font ROM; they are runtime data. To recompile:

    for name in hello sum save read; do
      python rfxpack.py --source payloads/$name.c --output payloads/$name.rfx --keep-elf payloads/$name.elf
    done

ABI callbacks: putc, puts, putu (0..65535), read_file (returns length or -1),
write_file (returns 0 or -1). The guest has no libc, M extension, dynamic symbol
linker, process isolation, POSIX syscalls, host filesystem, or network access.

## Firmware commands

| Command | Behavior |
|---|---|
| echo TEXT | Print text |
| sum N | Sum 1..N (0..9) |
| set NAME VALUE | Store a variable |
| get NAME | Read a variable |
| write NAME TEXT | Create or update a RAM file |
| cat NAME | Read a RAM file |
| ls / rm NAME | List or delete files |
| programs | List ROM applications (fib wc calc cp) |
| run NAME [ARGS] | Invoke a ROM application |
| load | Validate and copy the selected runtime payload |
| exec [ARGS] | Execute the loaded RAM program |
| status | Print last application/load status |
| help | Print commands |

Commands are delimited by semicolon or newline, names 1–7 bytes, values at
most 23 bytes. The shell retains two variable and two RAM-file slots.
load returns status 0 if successful, 2 for bad image; exec with no loaded
image prints NO IMAGE and sets 127. Returned application status is masked
to its low eight bits. Builtin commands other than load/run/exec do not change
it. The two program execution modes use the same guest ABI.

## Virtual address space and interpreter

| Addresses | Contents |
|---|---|
| 0x0000–0x17ff | 6 KiB read-only ROM (catalogue at 0x1780) |
| 0x1800–0x37ff | 8 KiB guest RAM (stack starts at 0x3800, grows down) |
| 0x2800–0x28bf | 192-byte fixed load window inside RAM |
| 0x4000–0x4040 | Read-only command input bytes and NUL |
| 0x4200–0x4203 | Read-only payload length |
| 0x4204–0x42d3 | Read-only payload data, 208 bytes |
| 0x4400 | Virtual UART, byte stores |
| 0x4404 | Virtual execution gate, aligned word stores from ROM only |

The ROM was expanded from 4 KiB to 6 KiB to keep all original programs and
the new loader. This changes raw guest memory addresses from v0.3; application
source ABI remains the same, but binaries linked for older slot addresses
must be rebuilt. The shipped ROM is 6,088 bytes including catalogue and
padding; 2,972 bytes of firmware and all four v0.3 ROM apps. There are 1,908
bytes available before the catalogue.

The CPU checks full addresses, load/store width and alignment. ROM fetches
are restricted to immutable predecoded instruction records. RAM fetches
require the fixed window, four-byte alignment, and a text length published
by the guest loader. The sealed load window rejects writes; only ROM code
can alter the execution gate. This is a bounded guest memory policy, **not**
a privilege separation or a security claim about font-engine bugs. All apps
share registers, RAM, and firmware, and can access guest code/data. The
payload cannot invoke arbitrary host functions through this ABI.

The dynamic decoder handles the same RV32I subset as the ROM emulator: add,
sub, shift, signed/unsigned comparisons, bitwise, LUI/AUIPC, JAL/JALR,
conditional branches, LB/LH/LW/LBU/LHU, SB/SH/SW, FENCE and EBREAK.
The implementation has no formal RISC-V certification. Support for large
JAL offsets is restricted by the small VM address space. Reserved or
unsupported opcode encodings fault. No guest ECALL. No RVC or RV32M.

Every render resets CPU state, clears RAM and replays the supplied transcript.
Screen remains 32×4 characters, clipping rather than scrolling. A glyph is
rendered through ordinary native FreeType with its protections enabled. The
font itself contains no OS-specific machine code.

## Verification and reproducibility

The compiled font, ELF files, images, source code and test data are shipped.
The toolchain is not needed to execute supplied programs, but is needed to
compile them or run architecture tests. To rebuild firmware and font:

    ./build_guest.sh
    python build_font.py

To test, use a C host compiler (gcc by default, HOST_CC=clang if needed) and
the RV32 toolchain:

    python verify.py
    python isa_tests.py
    python repack_test.py
    python runtime_tests.py

The native mini-rv32ima test oracle independently executes the same firmware
and payload with the raw bytes in its virtual input device. It is never used
by the production rendering path. The oracle is not a memory-isolation oracle;
fault tests for the font's execution gate check the actual native FreeType
rendered pixels directly.

- 55 shell/application regression transcripts compared against native oracle.
- 168 instruction checks in five independent ROM code probes.
- 168 **runtime RAM decoder** instruction checks in 44 independently compiled
  images, all executed through the shipped font.
- 24 external payload and loader validation cases, including a new program
  compiled after font build, with unchanged font SHA-256, a maximum-size image carrying 0xff in its
  last byte, and a nonzero entry offset.
- 4 ROM catalogue repacking cases, byte-identical firmware.
- 6 same-face payload swaps and reset checks; 10 same-face firmware replays;
  20 repeated renders and unhinted control.
- 11 runtime fault/limit probes: illegal/reserved instructions, unsupported
  ISA, jumping into read-only data, misalignment, write to sealed image,
  attempt to change gate from RAM, writing input device, jumping outside
  exec window, and infinite loop.

The nominal shipped guest budget is 3,072 total steps, including a separate
1,024-step limit for runtime-decoded instructions. This is intentionally more
conservative than v0.3's 4,096-step total: expanded input/decoder handling
increases native TT work. Simple ROM loop tests succeed up to 3,840 steps
with an experimental font; 4,096 and 8,192 trigger stock FreeType error 0x8b.
The dynamic infinite-loop test draws LIMIT 2800 at the runtime budget.
Complex inputs can still encounter native resource limits earlier; none have
been disabled. The visible FAULT and LIMIT outputs are generated by hint
bytecode. See the JSON and text reports for the measured results.

## What's still missing

The 192-byte program-image limit is not an OS binary loader. Runtime
payloads are fixed-base flat images. A genuine interactive shell with real
utilities needs substantially larger writable memory, bigger or chunked I/O,
a way to preserve guest state between renders (or a much longer replay),
and C runtime support. An appropriate next milestone is a compact loader/
paging or chunked data transport and a larger virtual filesystem, followed
by a small libc/syscall ABI. Keep the engine protections intact and test
whether the native interpreter budget permits each increase.

## License and third-party source

mini-rv32ima.h and LICENSE-mini-rv32ima are retained from v0.3 (Charles
Lohr, MIT). The header is used only for native differential testing.
The TrueType emulator is the Python-generated TT instruction program.
