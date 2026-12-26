# RISC.ttf v0.7 — guest-native stdin and pipelines

A runtime-programmable RV32I emulator made of ordinary TrueType hint instructions.
The C guest shell and independently compiled RV32I applications run entirely in
stock FreeType's TrueType interpreter. v0.7 extends v0.6's persistent shell
with guest-native file descriptor 0, input redirection, two/three-stage
buffered pipelines, and directly invocable cat, head, grep and wc filters.
Updated RFX4 utilities also consume the guest stdin stream. No host shell
parser, pipeline, filesystem implementation or RISC-V emulator runs in the
production terminal.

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
    python terminal.py

Example interactive session (each prompt is a new glyph execution; a full
pipeline is parsed and executed in one render, not split by the host):

    risc> writeln a FIRST
    risc> writeln a SECOND
    risc> cat a | grep FIRST
    FIRST
    risc> head -n 2 a | wc
    2 2 13
    risc> cat a | grep FIRST | wc
    1 1 6
    risc> grep SECOND < a > b
    risc> cat b
    SECOND
    risc> :payload utilities/grep.rfx
    risc> load
    LOADED
    risc> :payload -
    risc> cat a | exec FIRST | wc
    1 1 6
    risc> :save session.bin
    risc> :quit

The first pipelines consist of ROM filters; the last pipeline includes an
independently compiled RV32I RFX4 application in the middle. Use
`python terminal.py --state session.bin` to resume. A saved v0.6 checkpoint
can be used unchanged (including its loaded image), as tested with the
included fixture. The RFX4 executable address and session wire format remain
identical; this is compatibility, not an emulation of an old interpreter.

The only host commands are `:payload PATH` (select input bytes without loading),
`:payload -` (clear the input transport while preserving the loaded image),
`:save PATH`, `:restore PATH`, `:reset`, and `:quit`. They are transport and
session-management operations. All other input is passed unchanged to the font.
For heavier pipelines, clear the selected payload after a successful load using
`:payload -`; the executable remains in the checkpoint. Redundant payload
transport consumes native interpreter budget, and can make a pipeline that
works without it hit FreeType error 0x8b.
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

| Resource | v0.6 | v0.7 |
|---|---:|---:|
| Input bytes | 128 per transaction | 128 per transaction |
| Checkpoint | 2,304 B | 2,304 B (unchanged) |
| ROM | 7 KiB | 8.75 KiB |
| RAM | 8 KiB | 6.25 KiB |
| Runtime executable window | 1,024 B | 1,024 B |
| File capacity | 8 x 128 B | 8 x 128 B |
| Pipe buffers | None | 2 x 128 B, transient |
| Pipeline stages | None | Up to 3 |
| Variable-font axes | 1,983 | 1,983 |
| Glyph points | 20,226 | 20,226 |
| Guest budget | 3,584 | 3,584 |
| Runtime-decoded budget | 1,536 | 1,536 |
| Redirection | stdout > and >> | stdin <, stdout > and >> |
| Loaded program | One, persistent | One, persistent |

ROM grew into the old transient RAM region; BSS moved above the executable
window. The persistent state and executable addresses are unchanged. This
reduces general RAM, but still leaves room for two pipe buffers and stack.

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
window. Descriptors, stack, registers, stdin cursor, pipe buffers and transient redirect state reset.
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
| cat [FILE] | Copy a file or stdin; binary-exact when piped/redirected |
| head [-n N] [FILE] | First N lines, default 10, N=0..128 |
| grep PATTERN [FILE] | Literal case-sensitive line substring filter |
| wc [FILE] | Line, word, byte counts |
| ls / rm NAME | List/delete files |
| programs | List immutable ROM apps (fib wc calc cp) |
| run NAME ARGS | Execute ROM app |
| load | Validate and replace loaded runtime executable |
| exec ARGS | Execute current runtime image |
| status | Last filter/app/load or pipeline status, or redirection error |
| help | List commands |
| COMMAND > NAME | Create or truncate NAME and route stdout to it |
| COMMAND >> NAME | Create or append NAME and route stdout to it |
| COMMAND < NAME | Read file bytes via stdin |
| A \| B [\| C] | Sequential buffered pipeline (use the literal pipe operator) |

### Pipeline and input semantics

- All syntax is parsed by the emulated RV32I guest. The host transports raw
  ASCII, opaque payload/checkpoint bytes and glyph geometry only.
- Up to three sequential stages. Each non-final stage runs to completion with
  stdout captured in an unnamed, 128-byte binary buffer. The next stage reads
  it through fd 0; two alternating buffers prevent read/write aliasing.
  These buffers are in transient guest BSS, never in the eight persistent
  file slots or checkpoint. No process creation, scheduling, simultaneous
  execution, backpressure, or concurrent producer/consumer.
- Optional < FILE on the first stage, > FILE or >> FILE on the final stage;
  a single-stage command can have both (in either order). Spaces around
  operators are optional. Reject duplicate/misplaced redirects, empty
  stages, more than three stages and invalid filenames before dispatch.
  Names are 1–7 bytes; no quoting, escapes, regex, globbing, subshells,
  environment expansion or &&/||.
- cat/head/wc/grep accept a file or stdin (no filename or '-' selects stdin).
  Direct `wc` is line/word/byte counting; `run wc` remains the legacy ROM
  byte-count app. `grep` selects matching lines, preserving exact bytes and
  missing final LF, with exit 0 match, 1 no match, 2 usage error.
  For compatibility, direct `cat FILE` on the visible terminal adds LF when
  missing; pipe/redirect output and stdin cat are byte-exact.
- fd 0 is readable with a per-stage cursor. Repeated reads exhaust it, a
  zero-length read returns zero, and unconnected stdin is EOF. Seek/write/
  close on fd 0 are rejected. File descriptor 1 writes use the same stream
  sink as putc/puts/putu; fd 2 goes straight to the display. Some historical
  ROM apps still print their own diagnostics via stdout.
- Pipe overflow aborts the remaining pipeline with PIPE FULL and status 1,
  rather than silently truncating the stream. Final-file overflow produces
  REDIR FULL. Individual byte writes can retain the prefix that fits;
  numbered bulk writes fail without partial transfer. Ordinary command
  errors commit the state reached (side effects from earlier stages can
  persist). A VM FAULT, LIMIT or native FreeType rejection commits nothing.
  No automatic rollback for ordinary nonzero application statuses.
- Final-stage status is used (no pipefail). Legacy builtins that don't set
  status still behave as before when used standalone; pipeline stages
  reset status to zero before dispatch. Semicolon and LF delimit transactions
  of commands, each render still limited to 128 ASCII bytes. Computationally
  expensive inputs may exceed either the guest or the native interpreter
  budget even before a 128-byte buffer fills. The screen remains a clipped
  32 x 4 character glyph; case is visually uppercase.

## Address map and guest ABI

| Addresses | Meaning |
|---|---|
| 0x0000–0x22ff | 8.75 KiB ROM, catalogue 0x2280 |
| 0x2300–0x3bff | 6.25 KiB guest RAM; stack begins 0x3c00 |
| 0x2300–0x27ff | Persistent session structure and padding |
| 0x2800–0x2bff | Persistent 1 KiB executable window |
| 0x2c00 onward | Volatile BSS: descriptors, stdin state, two pipe buffers |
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
file only, SET/CUR/END=0/1/2. Descriptors close on each app return. v0.7 adds stdin read on fd 0 without
changing the existing v1 prefix, syscall numbers or fs_version=2. Older RFX4
images remain compatible, but stdin-aware images need v0.7 for fd 0.
No directories, permissions, heap, general libc, user/kernel isolation or
host syscall forwarding. The original runtime wc, head, cat, grep, stat,
copy and crtcheck utilities are included as source, ELF and RFX4. wc/head/
cat/grep now support a filename or fd 0 via utilities/stream.h. ROM cp is
text-oriented; runtime copy is binary-safe.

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
    python pipe_tests.py
    python bench.py

session_tests.py checks actual rendered pixels and compares every committed
2,304-byte checkpoint against independently executed mini-rv32ima guest memory,
including zero/high bytes, loaded code, alternate sessions, restored files,
program swapping, descriptor writes, redirection errors, eight file slots,
fault rollback and a saved state restored on a newly created face. No host
command implementation is involved. See JSON reports and logs for timing,
hashes, test outcomes and native-limit behavior.

### Observed results

On stock FreeType 2.13.3, Linux, final font SHA-256 `445cdfcec70643a9597af2d1311518bba51ff9ea536d5cfbb8d21bb1c3086449`:

- 123 differential stdin/pipeline transactions, each with a complete 2,304-byte
  checkpoint matching the native emulator byte-for-byte; median glyph-load
  time 7.00 ms. One pipeline fault rollback probe.
- 74 checkpoint regression transactions (68 committed, six malformed
  rejected), two additional fault/limit rollback probes.
- 58 shell/ROM cases, 20 repeated renders and ten same-face replays.
- 168 ROM ISA and 168 RAM ISA checks (44 independent dynamic images),
  24 runtime payload/validation cases, 12 fault/budget probes, six same-face
  payload swaps, and four ROM repack cases.
- 17 filesystem/utility scenarios. As in v0.6, three older combined
  transcripts (head, copy, eight-file probe) hit native FreeType 0x8b in
  a single render; all pass as separate checkpoint transactions.
- Four raster comparisons proved checkpoint export makes no visible
  difference for the same output. Full 128-byte binary pipe transfer,
  overflow, EOF and real saved-state migration all passed.
- ROM loop tests capped at the unchanged 3,584-step shipping budget.
  Experimental 4,096 and 8,192-step settings hit the native 0x8b limit.
  No native protections were disabled.

See the included results and logs for exact measurements and compatibility
limits. pipe_tests.py performs native differential verification of rendered
pixels and opaque checkpoint bytes, including direct and external pipelines,
fd 0 chunk/EOF behavior, binary streams, syntax failures, stderr, capacity
limits, fault rollback, full file slots and a genuine v0.6 checkpoint.

## Next milestone

v0.8 should enable multiple named independently compiled executable images
to coexist in guest storage, so pipelines can launch different loaded
programs without host payload selection or built-in filters. A bounded
executable catalogue/relocating loader and larger program/data transport
are natural next steps; actual concurrent processes are not needed for
this milestone. The project is a persistent command-boundary shell, not
a multitasking or POSIX operating system. Never bypass native interpreter
safety limits.

## Third-party code

mini-rv32ima.h and LICENSE-mini-rv32ima (Charles Lohr, MIT) are included for
differential testing only. The actual font VM is independently generated
standard TrueType bytecode. Runtime and utility implementations are original,
not copied from GNU or BusyBox.
