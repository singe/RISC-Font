# RISC.ttf v0.9 — a scriptable RISC-V shell in a TrueType font

A genuine runtime-programmable RV32I emulator, freestanding C shell, bounded
filesystem, pipelines, script interpreter and executable loader implemented
with standard TrueType hint instructions. The normal Linux and browser
terminals transport ASCII, raw executable bytes and opaque checkpoint bytes
through variation axes, then display the actual FreeType glyph raster.
They do not interpret shell syntax, expand variables, execute scripts or
emulate RISC-V. The native mini-rv32ima program is a **test oracle only**.

**Use this experimental font only in a dedicated test environment. Do not
install it system-wide.** It is not a sandbox/security boundary, POSIX
operating system, or host OS shell. Only load trusted RFX4 images and
checkpoints. The import format is neither encrypted nor authenticated.

## v0.9 highlights

- Quoted arguments, backslash escaping, scalar variable and status expansion,
  short-circuit AND/OR lists, and guest-file script execution.
- New optional guest syscall RS_ARGS and quote-aware argc/argv startup.
  An independently compiled `args` application demonstrates exact argument
  boundaries (including empty arguments), without changing the RFX4 ABI.
- Read-only 4 KiB firmware extension at 0x6000. The original RFX4 link
  address, persistent banks, checkpoint header and wire length are unchanged.
- Compact bulk TrueType preparation table and operand-specific dispatch:
  the font is almost half the size of v0.8 despite additional functionality.
- **Native Chromium CSS rendering now works**: eight commands, including
  loading and executing a runtime RFX4 image, matched all 4,480 expected
  screen dots. No WebAssembly used in that separate stateless test.
- The browser's persistent terminal still uses stock FreeType 2.13.3
  compiled to WebAssembly, and supports v0.8 checkpoint import unchanged.

## Quick start: browser

The standalone `demo.html` embeds the font, stock FreeType WASM bridge,
and bundled original RFX4 examples. Serve it instead of relying on an
attachment preview:

    python3 -m http.server 8000 --bind 127.0.0.1

Open http://localhost:8000/demo.html in a browser. Start with **Run
scripting demo**. It explicitly resets to a fresh guest session, installs
the independent args program, clears the payload input, then demonstrates
quoted values, variable expansion, argv, conditionals, and a saved script.
The final glyph shows SAVED. Every demo step is a genuine glyph render;
a multi-command script is passed unchanged to the font as one transcript.

The script editor accepts an ASCII transcript of up to 128 bytes, including
newlines. **Run script** sends the complete text in one render, never
splits it into host-side commands. The **Run named-program demo** from
v0.8 is also included: it installs rcat, rgrep and rwc, clears the payload
transport, writes a two-line file and runs the three-stage pipeline
`rcat demo | rgrep FIRST | rwc`, producing `1 1 6`.

Expand **Native browser font test (experimental)** to try direct CSS
rendering, independently of the WASM terminal. Set the transcript to:

    false || echo YES

Click **Load / render native glyph**. On the tested Chromium 156 Linux
build, the font loads and the actual glyph displays YES. Try `run calc 4+5`
or `set x 7;echo $x`. Select the bundled payloads/hello.rfx and enter
`load;exec NATIVE` to demonstrate native runtime RISC-V instruction decoding.
The native path is **stateless**: CSS offers no checkpoint outline readback
here. A successful FontFace load alone is not proof of execution; look for
the correct rendered output. Other browser engines/platforms are untested;
do not modify native browser protections. The WASM path is retained for
persistent state and cross-renderer experiments.

## Quick start: Linux/macOS shell

On Debian/Ubuntu:

    sudo apt install python3 python3-venv libfreetype6
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python terminal.py

On macOS, install FreeType using Homebrew and set FT_LIBRARY if it is not
automatically located. The shipped font and applications are prebuilt;
no RISC-V compiler is needed to run the terminal.

Try:

    risc> set x "HELLO WORLD"
    risc> echo "$x"
    HELLO WORLD
    risc> false && echo NO || echo YES
    YES
    risc> false;echo $?
    1
    risc> write s 'false || echo SAVED'
    risc> source s
    SAVED
    risc> :payload named/args.rfx
    risc> load args
    LOADED
    risc> :payload -
    risc> args "two words" "" XYZ
    9:TWO WORDS
    0:
    3:XYZ
    risc> :save state.bin

Resume with `python terminal.py --state state.bin`. v0.8 (5,504-byte)
checkpoints import without conversion. v0.6/v0.7 (2,304-byte) checkpoints
are upgraded by the guest. The host never parses the checkpoint.

Host commands: `:payload PATH`, `:payload -`, `:save PATH`,
`:restore PATH`, `:reset`, `:quit`. Other input is guest input.

## Shell language and limits

| Command / syntax | Behavior |
|---|---|
| echo TEXT; sum N | Print; sum 1..N (0–9) |
| set NAME VALUE / get NAME | Two persistent variables, name up to 7 bytes and value up to 23 bytes |
| write NAME TEXT / writeln NAME TEXT | Replace / append text + LF |
| ls; rm NAME | List/delete guest files |
| cat [FILE], head [-n N] [FILE], grep PATTERN [FILE], wc [FILE] | Built-in filters; no FILE or '-' selects stdin |
| programs; run NAME ARGS | List/invoke ROM or installed apps |
| load [NAME]; unload [NAME] | Install/remove selected raw RFX4 image |
| exec ARGS | Invoke unnamed image |
| NAME ARGS | Invoke named image if it is not a built-in |
| true; false; status; help | Status 0 / 1 / report previous status / command list |
| A \| B [\| C] | Up to three sequential buffered stages; last stage's status |
| COMMAND < FILE; > FILE; >> FILE | Stdin; stdout replace/append |
| A && B; A \|\| B | Short circuit based on last exit status; left associative |
| source FILE | Execute a copy of a stored ASCII script in the guest |

Semicolons and line feeds separate commands outside quotes. Single
quotes inhibit expansion; double quotes permit it. Backslash protects the
next byte outside single quotes (not a C-style escape syntax).
`$name`, `${name}`, and `$?` expand guest variables and the prior status.
Expandable names use ASCII letters/digits/underscore, up to seven bytes;
unset variables expand empty. Expansion is scalar: **no field splitting,
glob expansion or re-parsing as operators**. Literal spaces/metacharacters
are protected internally until argument parsing, then decoded in the guest.
Empty quoted arguments survive through the new argc/argv SDK. Whitespace
separates unquoted arguments; text built-ins retain their joined text
semantics. Built-ins now reset status on success and set nonzero on errors
(except status, which reports/preserves the previous value). This corrects
v0.8's sticky status behavior. Ordinary script/command errors can commit
earlier completed effects; syntax validation is incremental, not a
whole-script transactional parse.

Source files are up to 128 bytes of ASCII without embedded NUL. The guest
copies the file before running it, so modifying the original during
execution does not modify the active script. Nested source and source in
a redirected/pipelined command are rejected. There are eight file slots
of 128 bytes each, two 128-byte pipeline buffers, and two variables.
There is no shell process creation, concurrent piping, loops, functions,
globs, regex, command substitution, PATH search, POSIX compatibility or
host filesystem/network access. The 32x4 screen clips output and displays
case visually uppercase, with expanded scripting punctuation.

The renderer has a 4,096 guest-instruction budget per render and 1,536
dynamic instruction budget. No stock TrueType safeguards were raised.
A VM fault, budget limit, rejected checkpoint or native failure publishes
no commit, so the host preserves the previous state. Ordinary command
errors commit status and completed effects. Small scripts and two-stage
external pipelines with variable expansion pass. The exact same
three-stage external pipeline with a variable-expanded pattern can
exceed the guest budget; split the work into separate commands. A larger
experimental budget hit the stock opcode cap; extending execution via
guest-managed continuation is a future milestone, not implemented here.

## Executable catalogue and compatible SDK

Three named persistent executable banks (up to 1,024 bytes each), plus
one legacy unnamed bank. `load NAME` validates an RFX4 image; names match
`[a-z][a-z0-9_]{0,6}`. A fourth named image reports CAT FULL. A malformed
named replacement preserves its old image. All four banks coexist.
Unloading does not securely erase old bytes. ROM origin bounded transfer
selects a bank and copies the selected program into the fixed executable
overlay at 0x2800. The TT decoder cache is cleared before each seal.
There is no host code switching or ELF parsing at runtime.

The RFX4 wire format remains four little-endian words (magic RFX4,
padded image size, executable text size, entry offset), then flat
RV32I ILP32 code/data. It must be linked at 0x2800, be at most 1,024
bytes with no writable allocated global data/BSS. Use stack-only data.
The guest executes the tested RV32I subset, not RVC, M, privileged ISA
or ECALL. Independently compiled code can be installed without
rebuilding the font. The compiler, not the host renderer, produces RFX4.

Install Clang/LLD for RV32I (tested 19.1.7). Use RV_CLANG and RV_LLD
environment overrides if necessary:

    python rfxpack.py --crt --source named/args.c --output myargs.rfx --keep-elf myargs.elf
    python terminal.py --payload myargs.rfx
    risc> load myargs
    risc> :payload -
    risc> myargs "two words" ""

The stable API v1 prefix and filesystem ABI v2 are unchanged. Syscalls
1–7 are OPEN, READ, WRITE, CLOSE, SEEK, UNLINK, SIZE. fd 0 is stdin,
1 stdout, 2 stderr, 3–6 file descriptors. RS_VIEW (8, v0.8) returns a
read-only-by-convention guest buffer view valid within the current command.
New RS_ARGS (9, v0.9) returns a read-only-by-convention guest pointer to
protected raw argument spelling for the current app, or 0 in plain mode.
The v0.9 crt0 detects it and splits on unprotected spaces, decodes high-bit
literal bytes and the empty-word marker, then calls `risc_main`. On earlier
kernels the unknown syscall returns -1 and the CRT falls back to legacy
space splitting. Existing RFX4 images still get their original raw-string
entry ABI, with quotes removed and variables expanded; **legacy application
argument parsers cannot distinguish a quoted space from a separator**.
Recompile using the new CRT to opt into exact argv boundaries. Bundled
rcat/rgrep/rwc retain the fast v0.8 raw ABI.

## Resource and address map

| Resource | v0.8 | v0.9 |
|---|---:|---:|
| Read-only ROM available | 10 KiB | 14 KiB (2 segments) |
| RAM | 10 KiB | 10 KiB |
| Executable overlay | 1 KiB | 1 KiB |
| Persistent image banks | 4 | 4 |
| Wire checkpoint | 5,504 B | 5,504 B |
| Variation axes | 3,811 | 3,811 |
| Outline points | 23,426 | 23,426 |
| Guest instruction budget | 4,096 | 4,096 |
| Dynamic instruction budget | 1,536 | 1,536 |
| Prep table | 274,032 B | 79,643 B |
| Font file | 399,760 B | 207,124 B |

| Address range | Purpose |
|---|---|
| 0x0000–0x27ff | Primary ROM; immovable app catalogue at 0x2780 |
| 0x2800–0x2bff | Transient executable overlay |
| 0x2c00–0x30ff | Persistent header, variables, files |
| 0x3100–0x34ff | Unnamed executable bank |
| 0x3500–0x357f | Catalogue metadata |
| 0x3580–0x417f | Three named executable banks |
| 0x4180–0x4fff | Volatile BSS, buffers and stack (initial SP 0x5000) |
| 0x5400–0x5480 | Read-only command bytes and NUL |
| 0x5500 | Read-only checkpoint input flag |
| 0x5600–0x5a13 | Payload transport |
| 0x5c00/04/08/0c/10 | UART/exec gate/install DMA/commit/activate DMA |
| 0x6000–0x6fff | Read-only script and software extension ROM |

The v0.8 wire format (RSC8 version 2, 5,504 bytes starting at 0x2c00)
is unchanged. The v0.6/v0.7 format (RSC6 version 1, 2,304 bytes) is
accepted and migrated. Variation axes pack pairs of 7-bit ASCII bytes,
or seven bytes per four 14-bit values for binary payload/checkpoint data.
Commit markers are exact outline Y coordinates (173,82), followed by
5,504 byte-valued coordinates. It remains a command-boundary checkpoint,
not a CPU snapshot. Raw memory access is not an isolation boundary.

Compact prep encoding groups unsigned 16-bit initialization data into
standard NPUSHB/NPUSHW records with short, unrolled FDEF stores. This
replaces repeated individual address/data pushes and avoids excess LOOPCALL
iterations in prep. Immutable primary/extension ROM data and 8-word
decode records are mapped to disjoint storage regions. maxStorage is
60,800 slots (<65,536). Stock TrueType handler dispatch now fetches
only the operands used by each instruction, saving work on loads,
jumps and immediates. No interpreter settings were changed. The
unhinted negative control remains blank.

## Rebuild and verify

    ./build_guest.sh
    python build_font.py
    python rfxpack.py --crt --source named/args.c --output named/args.rfx --keep-elf named/args.elf
    python web/build_web.py

The archive includes the self-contained demo, exact TTF, sources, compiled
RFX4s, SDK, separate reference core, and test logs. The ROM packer can
relink separately compiled ROM applications while reusing the identical
firmware ELF. Guest firmware is RV32I, Clang/LLD 19.1.7. The native oracle
uses the upstream mini-rv32ima custom-memory-bus hooks for the unchanged
MMIO addresses. Native FreeType is not patched. The browser bridge binary
is unchanged from v0.8 since axis/outline/checkpoint dimensions are unchanged.
To rebuild the stock WASM renderer from sources, see web/build_freetype_wasm.sh;
it accepts absolute FT_SOURCE, WASI_SYSROOT and WASM_BUILTINS paths.
Third-party license notices are embedded in demo.html and included in
LICENSE-mini-rv32ima.

    python verify.py
    python isa_tests.py
    python runtime_tests.py
    python repack_test.py
    python fs_tests.py
    python session_tests.py
    python pipe_tests.py
    python catalogue_tests.py
    python script_tests.py
    python bench.py

Final SHA-256:
`41777f4cb2e7d937e99077019d1ca869a672dc3a172fa3e6123b361a505ad625`

Observed on stock Linux FreeType 2.13.3:

- 168 ROM and 168 dynamically decoded RAM ISA checks (44 independent images).
  24 payload/validation checks, 12 faults/budgets, six same-face swaps.
- 58 shell cases, 20 repeats, ten same-face replays, four ROM repack cases.
  17 runtime filesystem/utility cases, 122 previous pipeline transactions
  (one v0.8 invalid || case was transferred to the v0.9 scripting suite),
  74 checkpoint transactions, 45 catalogue transactions.
- 78 new script/argv/compatibility differential transactions and two
  boundedness/fault probes. Covers quotes, expansion without injection,
  status, short circuits, source, script mutation, fresh C argv app,
  both ordinary and variable-expanded external pipelines, and real v0.8
  image migration (byte-for-byte on a non-mutating blank render).
- 21 embedded WASM renders exactly matched native Linux FreeType's raster,
  all outline dots, and all 5,504 checkpoint bytes (wasm-render-results.json).
- Real Chromium 156 HTTP browser: script demo, multiline input, named
  pipeline, checkpoint export/reset/import/rerun, v0.7 migration, and
  no-hint negative control passed. Eight **native CSS** tests matched all
  4,480 expected glyph dots at 40 px including `load;exec NATIVE` with the
  independent hello RFX4. See native-css-results.json. The native path
  is stateless; browser WASM is still required for the persistent terminal.

## Next milestone — v1.0

The proof of feasibility is strong: a real runtime-programmable RISC-V
guest, shell and independently compiled apps run in an ordinary font,
including native CSS. v1.0 should focus on reproducibility, portability
(FreeType versions / platforms and native browser engines), a stable
documented SDK/checkpoint format, a measured execution-budget profile,
and user-facing diagnostics. Guest-managed command-boundary continuation
is a promising next step for larger scripts/pipelines, but is not part
of this release. Avoid bypassing stock interpreter safeguards.

## Third-party code

mini-rv32ima.h (Charles Lohr, MIT) is the separate test oracle. The font
VM, firmware, script parser and example utilities are independently
generated/original. Stock FreeType is the actual interpreter; the WASM
bridge only packs coordinates and reads the resulting geometry/raster.
