# RISC.ttf v0.2 — a compiled RISC-V shell inside a font

This release advances the v0.1 feasibility experiment to a freestanding C command shell executing in a TrueType instruction interpreter. All shell parsing, arithmetic, variable/file state and UART output are guest code running inside the font. The host supplies a transcript and rasterizes one screen glyph. It does not implement the shell.

## Quick start (macOS or Linux)

Do **not** install this experimental font system-wide. Extract the archive, enter this directory, and install FreeType if not already present. On macOS, for example:

    brew install freetype

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

The renderer locates the system FreeType library, including common Homebrew paths; set FT_LIBRARY to an absolute dylib/so path if needed.

### Interactive terminal

    python terminal.py

Example interaction (the screen is reconstructed on every render):

    risc> set x 7
    risc> get x
    7
    risc> write a HI
    risc> cat a
    7
    HI

The output screen shows the accumulated session output. Use :reset to clear the host transcript, or :quit to leave. The frontend's only state is the ASCII transcript; it obtains output by decoding the actual hinted 5×7 contours, not by interpreting the commands.

### Render a transcript directly

    python render.py 'set x 7;get x;write a HI;cat a'
    open render-output.png   # macOS

Other useful examples:

    python render.py 'write a HELLO;write b WORLD;ls;cat a;cat b'
    python render.py 'echo HELLO;sum 9;help'

The output image comes directly from FreeType rasterization of the U+E000 screen glyph, with no host-rendered replacement text. The CLI prints the pixel grid as an additional diagnostic. The 5×7 display substitutes uppercase forms for lowercase ASCII, but guest comparison and storage preserve the actual input bytes.

### Browser demonstration (experimental and untested)

    python -m http.server 8000

Open http://localhost:8000/demo.html. The JavaScript only packs input bytes into 32 variable-font axes. It has no shell parser or CPU. Browser/font-engine compatibility has not been verified; use the FreeType terminal above for the tested path. If the screen is blank, solid dots, or a missing glyph, the browser does not execute these hints as needed.

## Shell command set

A semicolon or newline separates commands. Names and command words are case-sensitive.

| Guest command | Operation |
|---|---|
| echo <text> | Print text |
| sum <0..9> | Sum integers 1 through N |
| set <name> <value> | Create/update a shell variable |
| get <name> | Print a variable |
| write <name> <text> | Create/update a RAM-backed file |
| cat <name> | Print a file |
| ls | List filenames |
| rm <name> | Delete a file |
| help | List commands |

The virtual shell has two variable slots and two file slots; each name has at most 7 ASCII bytes and each value at most 23. These are real C structs in emulated writable RAM, not host files. There is no external filesystem access, networking, process creation, or host syscall forwarding.

The transcript fits 64 ASCII bytes. Execution begins from a freshly initialized virtual machine each time. This is intentionally stateless between glyph renders, so a transcript can be replayed reliably in a caching font engine. Screen size is 32 columns × 4 rows (128 visible characters), clipped when full; output does not scroll. The shell is not POSIX-compatible.

## What's new vs v0.1

- Actual Clang-compiled freestanding C guest, linked from shell.c and startup.S. It is 1,543 bytes (1,468 bytes of executable code and 75 bytes of read-only data). All shell functions run as standard RV32I instructions.
- 4 KiB immutable program ROM and 8 KiB mutable byte-addressed private guest RAM. The stack, globals, BSS and RAM-backed files work normally.
- 32-bit registers represented by two 16-bit limbs to avoid relying on host integer overflow. Register and immediate add/subtract, comparisons, bitwise ops, shifts, load/store widths, branches, upper-immediate instructions, JAL, JALR, single-hart FENCE and EBREAK are implemented and tested. ECALL and unsupported instructions trap; no privileged features or extensions, no formal architectural certification.
- ROM instruction predecode: the builder mechanically converts each instruction's opcode and fields into an immutable record. The font still executes all instructions, resolves all branches at runtime, reads/writes guest RAM and updates 32-bit register state. Predecode is a legitimate ROM-emulator optimization, not execution ahead of time. This also means writable executable memory / dynamic program loading is not implemented in v0.2.
- 64 input bytes packed two 7-bit ASCII characters per F2DOT14 normalized axis.
- 32 × 4 framebuffer. Four real row components compose the screen glyph; parent TrueType instructions collapse unlit pixel contours. This is standard TrueType composite-glyph construction, avoiding the maximum simple-outline contour count.
- Bounded execution: maximum 4,096 guest steps in the shipped font. Exceeding the budget draws LIMIT; invalid guest operations draw FAULT. The font's guest budget does not override FreeType's own protection.

## Guest virtual address map

| Address | Device |
|---|---|
| 0x0000..0x0fff | 4 KiB read-only program ROM |
| 0x1000..0x2fff | 8 KiB RAM, cleared each render |
| 0x4000..0x4040 | 64-byte input and NUL |
| 0x4100 | Write-only virtual UART |

Loads/stores check full 32-bit calculated address, widths and alignment before reading or writing a mapped region. No guest pointer can access the host OS. The virtual UART accepts SB only; LF advances to the next row. The glyph's writable CPU state is reset on every render. ROM/predecode/bitmap tables are initialized in prep.

The font uses stock standard TrueType instructions in fpgm, prep and glyf. No custom table or WASM. The renderer uses GETVARIATION; compatibility with engines lacking that instruction is intentionally not claimed. The actual C bytecode is not embedded as executable host machine code.

## Build and tests

### Font build (precompiled guest included)

    python build_font.py
    python verify.py

verify.py uses a native C compiler (defaults to gcc, overridable via HOST_CC). It compiles the included upstream mini-rv32ima reference harness to compare actual font-rendered pixel geometry with the output of running the same RISC-V binaries natively in the reference emulator. It also validates independently specified shell outputs and destructive controls such as disabling hinting. The production renderer does not invoke this native reference.

### Recompile the guest C source

Install Clang/LLVM with RISC-V target support and ld.lld. The release build was tested with Debian Clang and LLD 19.1.7. If tools aren't on PATH, specify their full paths:

    RV_CLANG=/path/to/clang RV_LLD=/path/to/ld.lld ./build_guest.sh
    python build_font.py
    python verify.py

The linker script places initialized code/rodata in ROM and BSS in RAM; the startup assembly sets the guest stack pointer and calls the C shell. No libc or RISC-V M extension is required. The zip includes shell.elf, its flattened binary, and source.

### ISA tests

    RV_CLANG=/path/to/clang RV_LLD=/path/to/ld.lld python isa_tests.py

This independently generates five assembly test binaries, links each, builds a font with exactly that guest, tests the code against known expected register/memory results, and compares its PASS pixel output with native mini-rv32ima. 168 focused checks passed. This is not the official RISC-V architectural test suite nor per-instruction register equivalence for every possible bit pattern. The checks cover wraparound, positive/negative comparisons, edge shifts, random bitwise values, immediate operations, signed/unsigned loads, byte/halfword/word stores, branches, x0, and procedure calls.

### Alternative guests

A different compatible flat, read-only program may be supplied:

    python build_font.py --guest program.bin --elf program.elf --output test.ttf

If there is no corresponding ELF, pass --text-size with the number of executable bytes (a multiple of four). ROM must fit 4 KiB. Do not run arbitrary unreviewed programs/font files on an important workstation.

## Verified measurements

Linux, system FreeType 2.13.3 using FT_LOAD_PEDANTIC. See results.json and isa-results.json for exact run data.

- 33 command/transcript tests, all matched expected output and the native C oracle at the pixel level.
- 168 architectural checks across five separately compiled assembly guests, all passed in the font and reference emulator.
- 20 repeated renders; median 3.168 ms for write/cat replay, maximum 4.111 ms.
- 7 repeated/changed inputs on the same FreeType face including replay and reset checks: all passed, no old guest RAM leaked across renders.
- Median 2.447 ms across 33 shell tests. The largest shell test executed 2,271 guest instructions. Actual timings are glyph load measurements, not process launch/browser page load.
- 4,480/4,480 dots lit with hinting disabled; the visible shell output only exists when instructions run.
- Illegal instruction and invalid negative PC faulted. Infinite branch loop printed LIMIT up to 4,096-step budget. FreeType rejected 8,192-step test with native execution-limit error 0x8b. We retain the default 4,096 and do not modify native engine limits.

Infinite-loop benchmark (five renders per successful budget, full input initialization and screen rendering included):

| Guest budget | Median glyph load | Result |
|---:|---:|---|
| 128 | 1.956 ms | bounded LIMIT |
| 512 | 2.297 ms | bounded LIMIT |
| 1024 | 2.776 ms | bounded LIMIT |
| 2048 | 4.023 ms | bounded LIMIT |
| 4096 | 6.322 ms | bounded LIMIT |
| 8192 | not recorded | FreeType execution limit |

Budget ceilings depend on guest instruction mix and engine configuration, not only on the nominal guest instruction count.

## Limitations and next steps

- Linux FreeType tested, not CoreText, DirectWrite, or browser engines. No fallback IDEF for unsupported GETVARIATION. This is an experimental font, not a general font conformance or vulnerability assessment.
- This is a bare-metal single-process shell with finite RAM, a read-only predecoded ROM and tiny files/variables, not Linux or a POSIX shell. No executable loader, dynamic code, pipes, environment expansion or actual kernel yet.
- 4,096 guest-step budget and 64-byte input are intentionally conservative. Some long or computationally heavy transcripts may display LIMIT. The result is clipped to four display rows.
- Next: compact native instruction decode or invalidation of predecoded code for writable code, load/execute separate programs, a more realistic RAM filesystem, bounded paging of transcript/output, and broader tests on native font engines. A pure GSUB→hinting text input bridge remains open.

## Files

- RISC-Font-v02.ttf: ready-built font.
- shell.c / startup.S / link.ld / build_guest.sh / shell.elf / shell.bin: compiled shell and reproducible build.
- build_font.py / ttasm.py / bits.py: font and CPU code generator.
- render.py / terminal.py / demo.html: FreeType and optional browser frontends.
- verify.py / isa_tests.py / reference.c / mini-rv32ima.h: regression and native reference testing.
- results.json / isa-results.json / test-log.txt / isa-test-log.txt / execution-evidence.png / SHA256SUMS: execution and measurement evidence.

The original mini-rv32ima reference header by Charles Lohr (https://github.com/cnlohr/mini-rv32ima) is redistributed with its upstream MIT license; its C code is not in the font. The font's CPU instruction implementation is a custom TrueType implementation which uses mini-rv32ima as an independent native reference. Inspired by Shellvetica and TTF-DOOM. No third-party font artwork was copied.
