# RISC.ttf v0.6 — persistent guest shell sessions

A runtime-programmable RV32I emulator made of ordinary TrueType hint instructions.
The C guest shell and independently compiled RV32I applications run entirely in
stock FreeType's TrueType interpreter. v0.6 adds command-boundary checkpoints,
persistent files and variables, executable persistence, switching programs without
losing state, and guest-side stdout redirection. No native RISC-V emulator runs
in the production terminal.

**Use this experimental font only with the provided renderer in a test
environment. Do not install it system-wide.** This is a bounded emulator
research prototype, not a security isolation boundary or a POSIX system.

## Run it

The archive includes the actual TTF, compiled ROM and RFX4 applications.
No RV32 compiler is needed to execute them. On macOS, install FreeType
(`brew install freetype`), then in the extracted directory:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python terminal.py --payload utilities/wc.rfx

Example interactive session (each prompt is a new glyph execution):

    risc> writeln a FIRST
    risc> writeln a SECOND
    risc> load
    LOADED
    risc> exec a
    2 2 13
    risc> :payload utilities/head.rfx
    risc> load
    LOADED
    risc> exec -n 1 a > b
    risc> :payload utilities/copy.rfx
    risc> load
    LOADED
    risc> exec b c
    risc> cat c
    FIRST
    risc> echo MORE >> c
    risc> cat c
    FIRST
    MORE
    risc> :save session.bin
    risc> :quit

Resume using `python terminal.py --state session.bin`, then `cat c` or
`exec b c` (the actual loaded copy executable is in the checkpoint).

The only host commands are `:payload PATH` (select input bytes without loading),
`:save PATH`, `:restore PATH`, `:reset`, and `:quit`. They are transport and
session-management operations. All other input is passed unchanged to the font.
`:reset` discards the session, but keeps the selected payload. The latest
committed checkpoint remains unchanged on a guest fault, timeout, rejected
checkpoint or FreeType error.

To use a new face/process per command:

    python render.py 'write a HELLO' --state-out state.bin
    python render.py 'load' --payload utilities/stat.rfx --state-in state.bin --state-out state.bin
    python render.py 'exec a' --state-in state.bin --state-out state.bin

The third command returns 5 without receiving the executable payload. The
raw checkpoint file is the only persistent state. `render.py` without either
state argument still supports stateless multi-command renders. The native
renderer uses the installed system FreeType; set FT_LIBRARY if needed.
Stock FreeType 2.13.3 under Linux was tested; CoreText, DirectWrite and browser
engines are not verified. Optional demo.html is explicitly stateless; browser
CSS cannot read the checkpoint outline.

## Resource changes

| Resource | v0.5 | v0.6 |
|---|---:|---:|
| Input bytes | 128 per transcript | 128 per transaction |
| Checkpoint | None | 2,304 bytes |
| ROM | 6 KiB | 7 KiB |
| RAM | 8 KiB | 8 KiB |
| Runtime executable window | 1,024 B | 1,024 B |
| File capacity | 8 x 128 B | 8 x 128 B, persistent |
| Variable-font axes | 661 | 1,983 |
| Glyph points | 17,920 | 20,226 |
| Guest budget | 3,584 | 3,584 |
| Runtime-decoded budget | 1,536 | 1,536 |
| Redirection | None | stdout > and >> |
| Loaded program | One per replay | One at a time, persistent |

## Checkpoint protocol

Each glyph resets all writable CPU, memory, decoder-cache and output state.
Before executing the guest, GETVARIATION decodes up to 128 ASCII bytes,
1,040 RFX4 bytes, and a checkpoint into three bounded regions. Packing is
7 bytes in four 14-bit coordinates. The 2,304-byte checkpoint takes 330
groups (1,320 axes, including six discarded padding bytes), plus SLEN
(length 0 or 2304) and SENA (0 stateless, 1 exchange). All state is directly
copied by TT operations to the guest RAM at 0x2300. The host never interprets
the state layout in normal operation.

The first 1,280 bytes comprise a versioned shell state struct and reserved
padding: magic RSC6, layout version 1, last application/load status, entry
address, executable text length, two variable slots and eight file slots.
The next 1,024 bytes are the actual runtime image, not the host's selected
payload. The C guest validates the state header, entry/text range, file
lengths and names before executing commands, and reseals the executable
window. Descriptors, stack, registers and transient redirect state reset.
The checkpoint is not a mid-instruction CPU snapshot.

The guest ROM writes 1 to the commit register after reaching a command
boundary. The TT VM exports state only if session mode is enabled, the
commit write occurred, and the guest halted normally on EBREAK. The last
2,306 points of the composite screen glyph are zero-area vertical contours:
two exact y-coordinate markers (173,82), then the 2,304 opaque bytes as
individual 26.6 coordinates in the range 0..255. The first 17,920 points
remain the actual 32 x 4 character screen. State contours have no filled
area. The Python host gets the state via stock FreeType's outline API and
feeds it back on the next render. No undocumented persistence in interpreter
storage, no host VM state, no host filesystem semantics for guest files.

A failed render produces no committed state; the terminal keeps the previous
checkpoint. Ordinary command errors, including full redirected files, can
commit state. Checkpoints are raw, unencrypted and unauthenticated; use
only self-generated checkpoints from trusted sessions. Layout validation is
not security isolation or proof of provenance. The raw checkpoint can
contain data and code, including previous bytes in unused file/image slots.

## Guest commands and composition

| Command | Behavior |
|---|---|
| echo TEXT | Print text |
| sum N | Sum 1..N, 0..9 |
| set NAME VALUE / get NAME | Two variables (1–7-byte names, up to 23-byte values) |
| write NAME TEXT | Create or replace file |
| writeln NAME TEXT | Append text and LF |
| cat NAME | Print file (add LF if missing) |
| ls / rm NAME | List/delete files |
| programs | List immutable ROM apps (fib wc calc cp) |
| run NAME ARGS | Execute ROM app |
| load | Validate and replace loaded runtime executable |
| exec ARGS | Execute current runtime image |
| status | Last app/load status, or redirection error |
| help | List commands |
| COMMAND > NAME | Create or truncate NAME and route stdout to it |
| COMMAND >> NAME | Create or append NAME and route stdout to it |

Redirection applies to ROM built-ins and API putc/puts/putu and descriptor
1 writes. Descriptor 2 still goes to the display. One redirect per command,
no quotes, no stdin redirection or pipes. Full-file stdout byte writes
can retain the prefix that fits; numbered bulk writes fail if they would
overflow; REDIR FULL and status 1 report the failure. REDIR ERR denotes a
bad target or exhausted file slots. Semicolons and LF still delimit
commands within a transaction. A long command or computationally expensive
application can hit the guest or native engine limit; keep transactions
small. The display is 32 x 4 characters, clipped, uppercase glyph patterns.

## Address map and guest ABI

| Addresses | Meaning |
|---|---|
| 0x0000–0x1bff | 7 KiB ROM, catalogue 0x1b80 |
| 0x1c00–0x3bff | 8 KiB guest RAM; stack begins 0x3c00 |
| 0x2300–0x27ff | Persistent session structure and padding |
| 0x2800–0x2bff | Persistent 1 KiB executable window |
| 0x4000–0x4080 | Read-only ASCII input with trailing NUL |
| 0x4100 | Read-only state input flag (0 fresh, 1 restored, 2 bad length) |
| 0x4200–0x4203 | Read-only RFX4 transport length |
| 0x4204–0x4613 | Read-only payload bytes |
| 0x4800 | UART byte store |
| 0x4804 | ROM-origin word store: execution gate |
| 0x4808 | ROM-origin word store: bounded DMA copy |
| 0x480c | ROM-origin word store: checkpoint commit |

RFX4 is unchanged from v0.5: four little-endian 32-bit header fields (magic
RFX4, padded flat image length, executable text length, entry offset), then
flat RV32I ILP32 image linked at 0x2800. The guest validates the header and
initiates TT DMA itself. RAM instructions are decoded by TT on first fetch,
then cached until a gate change or render reset. ROM instructions are
mechanically predecoded during build. There is no host interpretation of
RFX4 or RISC-V. The supported ISA is the tested RV32I integer subset, not
RVC, M, privileged architecture, ECALL, or full conformance.

The v0.5 SDK and ABI are preserved: `api.h`, `minicrt.h`, `minicrt.c`,
`crt0.c` (context-aware argc/argv startup). The appended fs_version=2
extension is a guest-to-guest indirect C call, not an OS syscall.

| ID | Guest syscall | Arguments | Return |
|---|---|---|---|
| 1 | RS_OPEN | name, flags, 0 | fd 3..6 or -1 |
| 2 | RS_READ | fd, buffer, length | count, 0 EOF, -1 error |
| 3 | RS_WRITE | fd, buffer, length | count or -1 |
| 4 | RS_CLOSE | fd, 0, 0 | 0 or -1 |
| 5 | RS_SEEK | fd, signed offset, whence | position or -1 |
| 6 | RS_UNLINK | name, 0, 0 | 0 or -1 |
| 7 | RS_SIZE | fd, 0, 0 | size or -1 |

Flags RDONLY=0, WRONLY=1, RDWR=2, CREAT=0x100, TRUNC=0x200. Seek within
file only, SET/CUR/END=0/1/2. Descriptors close on each app return. No fd 0,
directories, permissions, heap, general libc, user/kernel isolation or
host syscall forwarding. The original runtime wc, head, stat, copy and
crtcheck utilities are included as source, ELF and RFX4; ROM wc is the
older byte-count app. ROM cp is text-oriented; runtime copy is binary-safe.

Compile a new app using a RISC-V Clang/LLD toolchain (tested Clang 19.1.7).
RV_CLANG and RV_LLD can select custom paths:

    python rfxpack.py --crt --source utilities/wc.c --output mywc.rfx --keep-elf mywc.elf
    python terminal.py --payload mywc.rfx

Applications must not have writable allocated globals or BSS.
Rebuild the firmware and font only to modify the VM, firmware or ROM apps:

    ./build_guest.sh
    python build_font.py

## Verification

Run from the project directory. verify.py compiles the separate MIT-licensed
mini-rv32ima oracle using the host C compiler (HOST_CC optionally selects it).
The production terminal never invokes the reference emulator.

    python verify.py
    python isa_tests.py
    python repack_test.py
    python runtime_tests.py
    python fs_tests.py
    python session_tests.py
    python bench.py

session_tests.py checks actual rendered pixels and compares every committed
2,304-byte checkpoint against independently executed mini-rv32ima guest memory,
including zero/high bytes, loaded code, alternate sessions, restored files,
program swapping, descriptor writes, redirection errors, eight file slots,
fault rollback and a saved state restored on a newly created face. No host
command implementation is involved. See JSON reports and logs for timing,
hashes, test outcomes and native-limit behavior.

### Observed results (stock FreeType 2.13.3, Linux)

- 74 differential checkpoint transactions: 68 committed snapshots matching the
  native oracle byte-for-byte, six malformed snapshots rejected without export.
  Median glyph-load time 6.59 ms across all transactions.
- Two fault/budget rollback probes (FAULT after a write and LIMIT on an infinite
  loop), 58 shell/ROM command cases, 20 repeated renders and ten same-face replays.
- 168 ROM ISA checks, 168 RAM ISA checks across 44 independent images, 24 runtime
  payload/validation cases, 12 runtime fault/budget probes and six same-face swaps.
- 17 utility/descriptor scenarios, including three formerly combined transcripts
  (head, copy, eight-file test) that hit FreeType's native 0x8b limit in one render.
  Their identical commands pass as separate checkpoint transactions; this
  regression is explicitly recorded in fs-results.json.
- The maximum 1,024-byte runtime image survives restore, including its final
  byte and dense binary data. Four raster comparisons confirmed state contours
  make no visible change for the same output.
- ROM loop stress passed through a 3,840-step experimental budget; 4,096 and
  8,192 hit the native limit. The shipped cap stays at 3,584. No native safety
  protections were relaxed.

Font SHA-256: `aabe5e2c8c9215c911b809879736bf1b1ee8465fa355bafb1663cc709848129c`.

## Next milestone

v0.7 should add stdin and bounded pipes (initially sequential buffered pipelines),
then multi-program executable storage or a relocatable loader. This is a
persistent command-boundary shell, not a multitasking operating system. No
pipes, input redirection, arbitrary ELF loading, or CPU suspend/resume yet.
The larger variation-axis count and cost of state transfer may challenge
other engines. Never bypass the native interpreter's safety limits.

## Third-party code

mini-rv32ima.h and LICENSE-mini-rv32ima (Charles Lohr, MIT) are included for
differential testing only. The actual font VM is independently generated
standard TrueType bytecode. Runtime and utility implementations are original,
not copied from GNU or BusyBox.
