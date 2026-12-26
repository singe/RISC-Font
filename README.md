# RISC.ttf v0.3 — separately compiled guest applications

A RISC-V emulator implemented entirely in ordinary TrueType hinting instructions,
running a freestanding C command monitor and independently linked RV32I programs.
The host only passes a transcript via variable-font axes and renders the screen.
No host-side guest instruction execution, command parsing, filesystem or syscall
forwarding occurs.

## Quick start (macOS or Linux)

Do not install this experimental font system-wide. Extract this archive and enter
its project directory. Install stock FreeType (e.g. `brew install freetype` on macOS)
and the Python dependencies:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python terminal.py

Try:

    risc> programs
    FIB WC CALC CP
    risc> run fib 8
    FIB WC CALC CP
    0 1 1 2 3 5 8 13

The screen is cumulative within a replay. Use `:reset` to start another session
and `:quit` to exit. Input and file contents are case-sensitive; the pixel alphabet
displays lowercase as uppercase. There is no installation or OS shell invocation.

For direct native rasterization:

    python render.py 'programs;run fib 8'
    python render.py 'write a HELLO;run wc a;echo BACK'
    python render.py 'write a HI;run cp a b;cat b;ls;status'
    python render.py 'run calc 2-7;status'

The default output is `render-output.png`; `--out` changes its name.
The CLI prints the glyph's pixel grid, not reconstructed application output.
The terminal reads the actual outline geometry and decodes the 5×7 glyphs.

If FreeType is not automatically found, set `FT_LIBRARY` to the absolute dylib/so
path. The tested version is stock FreeType 2.13.3 on Linux. macOS instructions are
provided but not tested on a Mac. Optional browser demo: `python -m http.server 8000`
and open localhost:8000/demo.html. Its JavaScript only encodes input bytes;
browser hinting/sanitizer compatibility remains unverified.

## What changed

| Capability | v0.2 | v0.3 |
|---|---|---|
| Compiled C shell | Yes | Yes |
| Separate compiled executables | No | Four |
| Application discovery | No | ROM catalogue |
| Program launch and return | No | Guest function pointer via JALR |
| Guest file API | Built-in commands | Callable ABI, guest-to-guest |
| Program exit status | No | `status` |
| Executable region validation | Contiguous text | Sparse ELF code ranges |
| Runtime writable executable loading | No | No |

The firmware is linked at zero; each application is separately compiled and
linked at its assigned ROM address with its own entry point and no firmware
symbols. The packer generates a catalogue at 0x0f80 containing a magic, record
count, and fixed-size records (8-byte NUL-terminated name, 32-bit entry, 32-bit text
size). The firmware reads this catalogue through normal guest memory operations.
`run` looks up the program at runtime; a real guest indirect call passes the
argument string and pointer to a table of guest ABI functions. The program runs,
calls back into firmware, returns an integer, and the shell continues executing
the next transcript command. No application-specific execution logic is in the
font builder or host.

## Command reference

| Shell command | Behavior |
|---|---|
| echo TEXT | Print text |
| sum N | Sum 1..N (0..9) |
| set NAME VALUE | Store a variable |
| get NAME | Read a variable |
| write NAME TEXT | Create or update a RAM file |
| cat NAME | Print a RAM file |
| ls | List files |
| rm NAME | Delete a file |
| programs | List applications from the ROM catalogue |
| run NAME [ARGS] | Invoke a separately linked program |
| status | Print last program return status (initially zero) |
| help | Print command list |

Semicolon or newline delimits commands. Names must be 1–7 bytes, values 0–23
bytes. Two variable slots, two file slots. Builtins do not modify application
exit status. A missing program returns 127 and prints NO APP. Application status
is the low eight bits of its returned integer.

| Application | Example | Output |
|---|---|---|
| fib | run fib 8 | 0 1 1 2 3 5 8 13 |
| calc | run calc 2-7 | -5 |
| wc | write a HELLO;run wc a | 5 bytes |
| cp | write a HI;run cp a b;cat b | HI |

`fib` accepts a count of 1–15. `calc` accepts two unsigned decimal operands
0–99 and + or -, optionally separated by spaces. `wc` counts bytes, not words.
`cp` copies RAM file contents (overwriting an existing destination). Successful
copy is silent. Apps return 0 on success, 1 on file error, 2 on invalid numeric
arguments.

## Build an application

The public header is `api.h`, using RV32I ILP32 calling conventions. Apps receive
a read-only argument string and pointer to the v1 function table:

```c
#include "api.h"
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    if (api->version != RISC_API_VERSION) return 99;
    api->puts("HELLO ");
    api->puts(args);
    api->putc('\n');
    return 23;
}
```

The remaining callbacks are `putu` (decimal 0..65535), `read_file` (return
length or -1; capacity includes NUL), and `write_file` (0 or -1).
Everything runs in the same emulated address space. Apps must use the stack for
mutable state; the linker rejects allocated writable app globals. Strings and
other constant data live in ROM. No libc, M extension, ELF runtime loader, argv
array, process isolation, or operating-system syscalls. ABI inputs/pointers
are trusted guest code, not isolated processes.

Compile and rebuild all default apps with Clang and LLD (tested Clang 19.1.7
targeting riscv32-unknown-elf):

    ./build_guest.sh
    python build_font.py

Use RV_CLANG and RV_LLD to select toolchain binaries, e.g. on macOS with Homebrew
LLVM installed, point them to the clang and ld.lld binaries under that prefix.

To build only a custom program and calc, without recompiling the firmware,
save the example above as hello.c in the project directory and run:

    python build_rom.py --firmware shell.elf --app hello=hello.c --app calc=apps/calc.c --output-dir custom
    python build_font.py --guest custom/rom.bin --manifest custom/rom-manifest.json --output custom/RISC-custom.ttf
    python render.py 'programs;run hello WORLD;status' --font custom/RISC-custom.ttf

Expected screen: HELLO CALC, HELLO WORLD, 23. The packer accepts up to four
unique program names (lowercase ASCII letters/digits, starting with a letter).
It extracts the allocated ELF sections and entry points, checks section
alignment, writable sections and ROM capacity, writes the catalogue and ROM,
and emits a manifest of executable regions and SHA-256 hashes. The app ELF
files and flat binaries are kept separately as evidence of the independent
build. Programs may be relocated/replaced during packing, not at render time.

## Emulator design

```
   ASCII transcript -> 32 variation coordinates -> TrueType GETVARIATION
                                                     |
             TrueType hint interpreter (stock FreeType)
             +------------------------------------------+
             | RV32I CPU: predecoded immutable opcodes  |
             |       firmware -> catalogue -> app       |
             |          ^      guest ABI       |        |
             |          +----- return status --+        |
             |  private RAM / stack / files -> UART     |
             +------------------------------------------+
                          |
                 TrueType screen contours -> raster
```

The host does not decode or execute instructions, access CPU registers or model
guest RAM. The builder mechanically predecodes instruction fields in each
executable ELF range, generating immutable dispatch records. Runtime guest
ALU, register state, memory accesses, control flow, UART and application logic
all execute as standard TrueType instructions. Predecode does not execute the
program. The CPU supports the same integer subset as v0.2: 32-bit registers
represented as two 16-bit limbs, integer ALU/compare/shift/bitwise instructions,
branch, JAL/JALR, LUI/AUIPC, byte/halfword/word loads and stores, single-hart FENCE,
EBREAK. Unsupported opcodes including ECALL trap. No privileged ISA or formal
architectural compliance claim.

| Guest addresses | Contents |
|---|---|
| 0x0000–0x0fff | Immutable 4 KiB ROM; firmware, apps, catalogue |
| 0x0f80 | Catalogue header and records (inside ROM) |
| 0x1000–0x2fff | 8 KiB mutable RAM, zeroed each render |
| 0x4000–0x4040 | 64 ASCII input bytes plus NUL |
| 0x4100 | Virtual write-only UART (byte stores) |

The shipped firmware is 2,584 bytes, including read-only data. Four program
images total 1,124 bytes plus alignment; 248 bytes remain before the catalogue.
The packed ROM file is 4,040 bytes including zero padding and catalogue.
Executable instruction bytes total 3,512. The catalogue and non-executable
gaps are never decoded as code. Instruction fetch checks alignment, ROM bounds,
and a valid immutable dispatch record. The VM rejects virtual writes outside RAM
except UART byte stores and rejects unsupported load ranges/alignment. This is
a guest memory boundary, not a claim about native font-engine security.

## Tests and evidence

The precompiled font and guest binaries are included. Rebuild and test:

    python verify.py
    python isa_tests.py
    python repack_test.py

`verify.py` needs a host C compiler (gcc by default; set HOST_CC=clang if needed)
to compile the separate, MIT-licensed mini-rv32ima reference oracle. It verifies
native expected output and the rendered FreeType pixel geometry. The reference
is **not** used during normal rendering. `isa_tests.py` builds five independent
assembly guests; `repack_test.py` builds a new app, relocates calc, removes fib,
and proves the unchanged firmware can discover, launch and return from the new
programs. It checks both the firmware ELF and flat firmware SHA-256.

Results from this release, stock FreeType 2.13.3:
- 53 shell/application transcripts, including files, copy, missing apps, exit
  status, and shell continuation.
- 168 independent architectural checks across five RV32I test binaries.
- 4 catalogue/repack cases, with byte-identical original firmware.
- 20 repeated renders and 10 same-face replays including state reset.
- Unhinted control (all 4,480 pixel contours lit), illegal opcode,
  negative PC and non-executable fetch diagnostics.
- Infinite-loop budget tests: bounded LIMIT through 4,096 instructions;
  an experimental 8,192-step loop hits FreeType's native error 0x8b.
  No engine limit has been disabled.

Detailed logs and JSON reports accompany the archive. The evidence PNG is a
montage of the actual rasterized U+E000 glyph bitmap for several input transcripts,
not a mock-up. The application text is in the font's output, not a host overlay.

## Limits and next step

The shipped font is approximately 116 kB, with a 4 KiB read-only guest ROM,
8 KiB RAM, 4,096 guest step budget, 64 input bytes and 32×4 visible screen.
Each glyph render reboots the guest and replays its transcript. Output clips
rather than scrolls. The terminal stores only the transcript. This is a shell-like
command monitor with linked applications, not a POSIX shell or Linux. Applications
share the guest's memory and cannot launch arbitrary binaries from RAM.

The next architectural milestone is runtime instruction decode and a bounded
RAM executable region / loader, so an independently compiled program could
be supplied as data rather than rebaked into a font. Larger input and output
and a scalable guest memory representation are also necessary before a
more realistic interactive shell. Preserve stock-engine bounds and add
differential tests for each step; do not disable native font-engine safeguards.

## Third-party source

mini-rv32ima.h and LICENSE-mini-rv32ima are retained from v0.2 (Charles Lohr,
MIT). The header is used only by reference.c for native differential testing.
The TrueType emulator itself is the Python-to-TT implementation in build_font.py.
