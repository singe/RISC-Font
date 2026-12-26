# RISC.ttf v0.8 — persistent named executables

A genuine runtime-programmable RV32I emulator, freestanding C shell, bounded
filesystem, pipelines and application loader implemented with standard
TrueType hint instructions. The production Linux and browser terminals do
not interpret RISC-V, shell syntax, files or pipes. They transport ASCII,
raw executable bytes, and opaque checkpoint bytes through variation axes,
and display the actual FreeType glyph raster. The native mini-rv32ima
program is a **test oracle only**.

**Use this experimental font only in a dedicated test environment. Do not
install it system-wide.** It is not a sandbox/security isolation boundary,
a POSIX system, or an OS shell. Only load trusted RFX4 programs and
checkpoints. The import format is unencrypted and unauthenticated.

## Quick start

### Web terminal (no compiler, no dependencies beyond a browser)

`demo.html` is self-contained; it embeds this exact TTF, stock FreeType
2.13.3 compiled to WebAssembly, the C bridge and bundled RFX4 applications.
Serve the directory containing the HTML rather than opening an attachment
preview, e.g. on a local machine:

    mkdir -p /tmp/risc-web
    cp demo.html /tmp/risc-web/
    cd /tmp/risc-web
    python3 -m http.server 8000 --bind 127.0.0.1

Open http://localhost:8000/demo.html in Chrome. Click **Run named-program
demo** (explicitly starts a fresh session). It installs rcat, rgrep and rwc,
clears the selected payload, writes a two-line file, and executes a single
three-stage pipeline that produces `1 1 6`. Alternatively select a bundled
RFX4, type a name and click **Install named**. Use `programs` to query the
guest's catalogue. State export/import works with the Linux terminal.

The HTML uses stock FreeType in-browser. No actual RISC-V emulator is in
WASM or JavaScript; WASM is only the font interpreter. The native CSS test
is separate and stateless, and Chromium's OTS rejects this release's
274,032-byte prep table (120 KiB limit). Do not change browser protections.
The no-hint negative control is now **blank**, not a filled grid: v0.8
optimises glyph painting by lighting only the necessary dots.

### Linux/macOS terminal

Install system FreeType, Python 3 and a venv. On Debian/Ubuntu:

    sudo apt install python3 python3-venv libfreetype6
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python terminal.py

On macOS use `brew install freetype`. Set `FT_LIBRARY` if the installed
library is not automatically located. The archive includes the font,
compiled utilities and firmware; the RISC-V toolchain is not needed to run.

Example (each prompt is a separate genuine font render, including the
entire final pipeline in **one** render):

    risc> :payload named/rcat.rfx
    risc> load rcat
    LOADED
    risc> :payload named/rgrep.rfx
    risc> load rgrep
    LOADED
    risc> :payload named/rwc.rfx
    risc> load rwc
    LOADED
    risc> :payload -
    risc> programs
    FIB WC CALC CP RCAT RGREP RWC
    risc> writeln a FIRST
    risc> writeln a SECOND
    risc> rcat a | rgrep FIRST | rwc
    1 1 6
    risc> rgrep SECOND < a > b
    risc> cat b
    SECOND
    risc> :save state.bin

Resume with `python terminal.py --state state.bin`. The older v0.6/v0.7
2,304-byte checkpoints are accepted directly and upgraded by the guest to
the 5,504-byte v0.8 protocol. The host doesn't decode old state.

The host-side commands are exactly `:payload PATH`, `:payload -`, `:save
PATH`, `:restore PATH`, `:reset` and `:quit`. Everything else is guest input.

## v0.8 catalogue and semantics

- Three named persistent executable banks, **independently** sized up to
  1,024 bytes each; a fourth bank supports the backward-compatible unnamed
  `load` / `exec ARGS` interface. The four banks coexist.
- `load NAME` validates the selected RFX4 and installs/replaces the named
  image; names match `[a-z][a-z0-9_]{0,6}`. A fourth named image reports
  `CAT FULL`. A malformed replacement leaves an existing named image
  installed. Invalid unnamed load retains v0.7 behavior (no unnamed image).
- `unload NAME` removes a named image; bare `unload` removes the unnamed
  image. Old bytes may remain in the unused raw checkpoint bank; do not
  treat unloading as secure erasure.
- `programs` lists the immutable ROM programs followed by installed names.
  Direct commands resolve built-ins first, then named images. `run NAME ARGS`
  resolves ROM names first, then named images. Use unique names such as
  rcat/rgrep/rwc to avoid name collisions. `exec ARGS` invokes only the
  unnamed image. All command resolution is in the guest.
- The guest selects a bank and issues bounded ROM-origin transfer operations
  to copy payload -> storage on install or bank -> overlay on activation.
  Every application uses the same fixed linked address 0x2800. No host
  code switching, relocation, ELF parsing or executable interpretation
  occurs during shell runs. Only the overlay can be sealed for execution.
  The TT decoder cache is cleared before each seal.
- Persistent banks and catalogue metadata cannot be written directly by
  guest RAM-origin store instructions; ROM guest code controls the banks.
  This is an extra integrity check, not memory isolation. Applications have
  access to guest RAM through the ABI and the experimental VM.
- Existing independently compiled RFX4 images use the same layout and
  entry address. The supplied `named/` programs are separately compiled
  C tools optimized for the budget using a guest buffer view syscall.
  The older `utilities/` remain available and retain their argv runtime.
  The optimized tools support literal grep, optional file or stdin, and
  binary-safe data; they are not GNU/POSIX implementations.

### Shell commands

| Command | Behavior |
|---|---|
| echo TEXT; sum N | Print; sum 1..N (0–9) |
| set NAME VALUE / get NAME | Two persistent variables |
| write NAME TEXT / writeln NAME TEXT | Replace / append text plus LF |
| ls; rm NAME | List/delete guest files |
| cat [FILE], head [-n N] [FILE], grep PATTERN [FILE], wc [FILE] | Built-in filters; no FILE or '-' selects stdin |
| programs; run NAME ARGS | List/invoke ROM or named programs |
| load [NAME]; unload [NAME] | Install/remove selected raw image |
| exec ARGS | Invoke unnamed image |
| NAME ARGS | Invoke a named image when it is not a built-in |
| status; help | Last status; command list |
| A \| B [\| C] | Up to three sequential buffered stages |
| COMMAND < FILE; > FILE; >> FILE | Stdin; stdout replace; stdout append |

Semicolon/LF separate commands in a 128-byte ASCII transcript; no quotes,
regex, globbing, shell variables in arguments, &&/|| or script execution.
Files consist of eight slots of 128 bytes each. Pipelines are sequential,
not concurrent; two 128-byte buffers alternate, with explicit overflow
errors and no host shell parsing. An ordinary guest command error can
commit its side effects; a VM fault, budget limit, rejected checkpoint or
native FreeType failure commits nothing. The host keeps the old checkpoint.
The terminal screen is 32 x 4 character cells, clips output, displays
visually uppercase text, and is not a full text terminal.

## Resource and address map

| Resource | v0.7 | v0.8 |
|---|---:|---:|
| ROM | 8.75 KiB | 10 KiB |
| RAM | 6.25 KiB | 10 KiB |
| Executable overlay | 1 KiB | 1 KiB |
| Persistent executable banks | 1 | 4 (3 named + 1 unnamed) |
| Wire checkpoint | 2,304 B | 5,504 B |
| File / pipe capacity | 8 x 128 B / 2 x 128 B | unchanged |
| Variation axes | 1,983 | 3,811 |
| Outline points | 20,226 | 23,426 |
| Guest step budget | 3,584 | 4,096 |
| Dynamic instruction budget | 1,536 | unchanged |
| Font prep bytes | 173,629 | 274,032 |

The v0.8 TT instruction count is reduced through exact scaled integer
division, one-evaluation remainders, operand-pointer decode records,
direct chunk-based shifts, fast regular-memory paths, and glyph lighting
only for required dots. These are changes to the generated font bytecode,
not to the stock interpreter safeguards. The guest limit increased to
4,096 because stock FreeType accepts it in the bounded-loop test; the
native opcode cap can still reject some workloads sooner.

| Address range | Purpose |
|---|---|
| 0x0000–0x27ff | 10 KiB immutable ROM (catalogue at 0x2780) |
| 0x2800–0x2bff | transient 1 KiB executable overlay |
| 0x2c00–0x30ff | persistent state header, variables, files and reserved padding |
| 0x3100–0x34ff | unnamed executable bank |
| 0x3500–0x357f | catalogue metadata |
| 0x3580–0x417f | three named 1 KiB executable banks |
| 0x4180–0x4fff | volatile data, pipe buffers, stack (SP starts 0x5000) |
| 0x5400–0x5480 | read-only command bytes and NUL |
| 0x5500 | read-only checkpoint input flag |
| 0x5600–0x5a13 | payload length and RFX4 transport |
| 0x5c00 / 04 / 08 / 0c / 10 | UART / executable gate / install DMA / commit / activate DMA |

The state is contiguous from 0x2c00 through 0x417f. It begins with an
RSC8 version-2 header, retaining the legacy struct and legacy image as
the initial 2,304 bytes. Import of old RSC6 version-1 validates and
migrates in the guest. The exact old image length was not kept by the
old format, so migration uses the old full 1,024-byte bank with its
original validated text and entry. Unused bytes can contain old data.

Packing: 64 command axes pack pairs of 7-bit ASCII bytes, 596 payload
axes pack four 14-bit values per seven bytes, and 3,148 checkpoint
axes pack the state the same way; PLEN, SLEN and SENA are the remaining
axes. The state contour has two exact commit marker y-coordinates (173,
82), then 5,504 byte-valued y-coordinates. 17,920 screen points stay
separate. Export does not create a mid-instruction CPU snapshot.
Legacy state is accepted at length 2,304, the new wire length is 5,504.

## Build independently compiled programs

The RFX4 wire format and application entry ABI are unchanged: four
little-endian words (magic, padded image size, executable text size,
entry offset), then the flat RV32I ILP32 program linked at 0x2800. Up to
1,024 bytes, no writable allocated global data/BSS. Use stack-only
writable storage and the guest context-based API. Supported ISA is the
tested RV32I integer subset, not RVC, M, privileged execution or ECALL.

Install Clang and LLD with the RV32I target available. Tested Clang 19.1.7.
Set RV_CLANG and RV_LLD to custom paths, then:

    python rfxpack.py --source named/rcat.c --output mycat.rfx --keep-elf mycat.elf
    python terminal.py --payload mycat.rfx
    risc> load mycat
    risc> :payload -
    risc> mycat somefile

Use `--crt` to link argc/argv startup for an application implementing
`risc_main` (see `utilities/wc.c`). No font rebuilding is needed to compile
or install a new application.

`api.h` preserves API version 1, filesystem ABI version 2 and syscalls
1–7: OPEN, READ, WRITE, CLOSE, SEEK, UNLINK, SIZE. fd 0 is stdin, fd 1
stdout, fd 2 stderr, 3–6 guest file descriptors. A new optional syscall
RS_VIEW (8) takes a name pointer (or 0 for stdin) and a guest pointer
to a length word; returns a guest address or -1. The view is read-only
by API convention, valid within the current command; stdin view consumes
the remaining stream. Older kernels reject unknown syscalls. The
optimized named tools use RS_VIEW, so they specifically require v0.8;
previous applications built against the normal SDK remain compatible.
Raw hardware I/O and RAM addresses changed; programs relying on those
rather than the SDK may require updates.

## Rebuild the font and browser demo

    ./build_guest.sh
    python build_font.py
    python web/build_web.py

The last command uses the supplied browser renderer binary and outputs
the self-contained demo.html. For the same unchanged stock FreeType
version, rebuilding just the font does not require rebuilding the
WASM bridge provided the axis count and checkpoint shape stay unchanged.
If changing these dimensions update both the bridge and page template.

To rebuild the browser engine, use FreeType 2.13.3 unmodified source,
a WASI libc sysroot with exception-enabled libsetjmp, Clang/LLD 19 and
the wasm32 compiler runtime. `web/build_freetype_wasm.sh` accepts
FT_SOURCE, WASI_SYSROOT and WASM_BUILTINS paths. Debian packages
clang-19, lld-19, wasi-libc, libclang-rt-19-dev-wasm32 and the original
FreeType 2.13.3 source were used. The shell script preserves the tested
compiler/linker settings and is configurable for other installations.
The FTL, WASI libc, LLVM runtime and mini-rv32ima notices are embedded
in the page as well as the mini-rv32ima license in the archive.

## Verification (stock FreeType 2.13.3, Linux)

    python verify.py
    python isa_tests.py
    python runtime_tests.py
    python repack_test.py
    python fs_tests.py
    python session_tests.py
    python pipe_tests.py
    python catalogue_tests.py
    python bench.py

Results for SHA-256
`19ea0f1363f3e0ba4646368bdef319f24a70609fc43b1891a5a3c5c10da79158`:

- 168 ROM ISA checks and 168 RAM ISA checks (44 independently compiled
  images), 24 runtime payload cases, 12 fault/budget cases, six same-face
  swaps and four ROM repack tests.
- 58 shell commands, 20 repeat renders and ten same-face replays. The
  no-hint control is blank. 4,096 guest steps pass the loop probe;
  the 8,192 experimental build remains rejected by the native opcode cap.
- 17 runtime C/filesystem tests, 123 pipeline/stdio differential
  transactions, 74 checkpoint regression transactions.
- 45 new catalogue differential transactions, including named load,
  replacement failure preservation, full catalogue, unload/reuse, legacy
  compatibility, three external applications in one render, checkpoint
  branching, migration, byte-accurate max-size images, independent fresh C
  code compiled after font creation, and malformed state rejection.
  Two separate named-app fault rollback checks passed.
- Three external stages using the new named utilities produce 1 1 6
  from 3,271 guest instructions in a single glyph. The prior larger
  argv-based cat/grep/wc programs work as named applications individually,
  but their combined pipeline can exceed the native instruction cap
  (observed error 0x8b). The demo intentionally uses the optimized
  standalone C tools rather than claiming unrestricted pipeline capacity.
- Chromium 156 HTTP browser test: named demo, zero selected payload
  after install, checkpoint export/import and rerun, legacy checkpoint
  import and no-hint control passed. Eleven embedded WASM renders
  matched native FreeType bitmaps, outline dots and all checkpoint bytes.
  Native CSS loading was rejected by OTS, as expected. Other browsers and
  font engines have not been tested.
  
Result JSON and logs accompany this package. All fonts and payloads are
prebuilt; tests require the RISC-V and host C toolchains.

## Next milestone: v0.9

Resource optimisation and shell scripting (quoted args, variable expansion,
status and conditional composition). Guest-managed continuation between
glyph renders is a future option if more complex scripts exceed native
interpreter limits. No concurrent processes or Linux boot yet. Native CSS
compatibility is a stretch goal, not a target that warrants changing a
renderer security setting.

## Third-party code

`mini-rv32ima.h` and `LICENSE-mini-rv32ima` (Charles Lohr, MIT) provide the
separate differential test oracle. The font VM and guest utilities are
independently generated/original. Stock FreeType is used for rendering
only. No host shell or RISC-V interpreter runs in the production terminal.
