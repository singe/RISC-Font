# RISC.ttf — executable RISC-V code inside a TrueType font

## Result

This is a successfully tested feasibility proof, not a production font or a complete RISC-V system.

A conventional TrueType variable font contains a small RV32I-subset fetch/decode/execute loop, a replaceable guest program, a virtual byte-addressed ROM/input area, a virtual UART, and an eight-character bitmap display. The emulator, command parser and computation run in TrueType hinting bytecode executed by FreeType. The host renderer only passes input via variable-font axes and asks FreeType to render the glyph "A". No WebAssembly, host shell execution, external service or custom shaping engine is required for computation.

The built-in 308-byte guest is a miniature command monitor that implements `sum N` (sum the integers 1 through N, where N is 0–9), `echo X` (up to three ASCII characters), and error handling. Glyph styling maps ASCII lowercase to uppercase for the visible 5×7 bitmap. It is not a POSIX shell or a full RV32I implementation.

## Quick start (macOS / Linux)

Do not install the experimental font globally. Work from the extracted directory.

On macOS, install FreeType if needed:

    brew install freetype

Create a local virtual environment and install the two Python dependencies:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install fonttools pillow

The runner finds the system FreeType library, with common Homebrew paths as fallbacks. If not found, set `FT_LIBRARY` to the absolute dylib/so path.

Render and print the result as a pixel grid:

    python render.py 'sum 7'
    open render-output.png  # macOS

Other examples:

    python render.py 'sum 9'
    python render.py 'echo HI'
    python render.py 'bad'

The result is drawn to `render-output.png` (or choose `--out filename.png`). The separate compiler-generated guest takes two ASCII digits:

    python render.py '45' --font llvm-guest.ttf

It should render 9. This code was compiled independently by LLVM's RISC-V backend from LLVM IR, not hand-assembled by the POC guest assembler.

## Optional browser demonstration (not verified)

Run a local HTTP server and visit the demo page:

    python -m http.server 8000

Open http://localhost:8000/demo.html. The browser's TrueType engine must execute the font's hinting code, including GETVARIATION. The JavaScript only transports up to eight input bytes into variation coordinates; it does not parse or execute commands or calculate output. If the browser displays solid blocks or a plain A, use the verified FreeType runner instead. Chromium was unavailable in the test workspace, and Apple's CoreText/DirectWrite have not been tested.

## Build / verify

    python build_font.py
    python verify.py

The second command requires a native C compiler available as `gcc` (Apple Clang's gcc alias can be used). It builds the bundled original mini-rv32ima C reference engine, executes identical guest binaries, and compares the expected pixel grid with the actual hinted outline loaded in FreeType's pedantic mode. The font renderer never calls the reference emulator.

Optional independent compiler validation (requires libLLVM with RISC-V support; tested with libLLVM 19):

    python verify.py --llvm

Set LLVM_LIBRARY if autodetection fails. The optional script accepts LLVM IR, uses LLVM's target machine C API to emit an ELF32 RISC-V object, extracts its relocation-free .text section, and loads the resulting binary into an otherwise identical font emulator.

Rebuild with a different, compatible freestanding flat guest:

    python build_font.py --guest-bin new-guest.bin --output new-font.ttf
    python render.py 'input' --font new-font.ttf

The initial guest needs 10 RV32I instructions. The emulator supports ADDI, ADD, SUB, LBU, SB (UART only), BEQ, BNE, BLT, BGE, and EBREAK (halt). Unsupported instructions and invalid addresses trap. It implements small signed operands for this experiment, not all 32-bit overflow/bitwise semantics. New guests must obey the POC subset and memory map. A complete RV32I emulator is future work.

## Architecture

- `fpgm` defines the CPU's step function: fetches the four bytes at the guest PC, decodes opcode/register/immediates, executes the implemented operation, and commits the result. It is approximately 1.1 KB of TrueType machine code.
- `glyf` contains a screen glyph with 280 preallocated rectangular pixel contours. Its bytecode resets scratch state, initializes the guest binary and bitmap table, reads 8 variable axes using GETVARIATION, calls the step function with a fixed count of 128 guest instructions, and paints the UART output by collapsing unlit contours along the Y axis. There is no cross-glyph state.
- 32 virtual registers plus PC and scratch values live in the font's TrueType storage area.
- ROM and input are separate from host memory: guest address 0..511 holds the program; address 512..519 is the input; 520 is NUL. Loads are bounded below UART address 768, stores are permitted only at address 768 (virtual output).
- The host is not the CPU: render.py loads a face and sets variation coordinates, calls FT_Load_Char and reads the glyph's resulting geometry. demo.html sets CSS font variation axes and relies on the browser's font engine to render.
- No hidden or custom OpenType tables: the font uses normal fpgm, prep, glyf, fvar, gvar etc.

## Verification

FreeType 2.13.3, Linux, pedantic mode (font errors are not silently ignored):

- All 19 command cases matched native mini-rv32ima reference output at the pixel level.
- A replacement 48-byte guest emitted RV32I without changing CPU logic. The existing CPU executed a different binary and the renderer drew its output.
- The 24-byte LLVM-generated guest ran three different inputs and matched mini-rv32ima.
- An infinite branch loop displayed TRAP rather than running unbounded (128 guest instructions maximum).
- With hinting disabled the screen is entirely lit: 280/280 cells. This control proves the visible message is not a static stored outline.
- 30 consecutive runs with fresh FreeType faces tested deterministic replay. Measured times are per-glyph load, not process or page load. See results.json.
- Full table decompilation and checksums were verified with FontTools. This is not a CVE assessment or an exhaustive fuzzing exercise.

Pillow's linked FreeType 2.14.3 also rendered `SUM=28` for the sum 7 input.

## Limitations and next steps

- There is no arbitrary persistent shell session, filesystem, ELF loader, guest RAM write, general 32-bit arithmetic or full ISA conformance yet.
- Input is transported through eight variation axes (one byte each). No portable GSUB → hint-VM dynamic text bridge was established.
- Font hinting isn't guaranteed on every platform and FreeType can suppress horizontal hinting movements. Y-axis geometry worked in the tested interpreter. GETVARIATION is not available in all engines; this experimental font does not provide a fallback IDEF.
- The test intentionally runs a bounded subset. No host file access, socket I/O, native system calls or actual operating-system instructions are exposed by the guest.
- Next: implement lossless 32-bit arithmetic using limbs, full RV32I decoding and read/write RAM, differential per-instruction tests, more I/O buffer capacity, a freestanding C guest shell and deterministic replay of longer command transcripts.

## Project files

- RISC-Font-PoC.ttf: built main font.
- build_font.py: generator and TrueType bytecode emitter; hand-translated core, not a general C compiler.
- guest.py, guest.bin, guest.disasm.txt: original assembler/guest and raw RISC-V code.
- bits.py: original simple 5×7 pixel patterns.
- render.py: verified FreeType-only rendering host.
- verify.py, reference.c, mini-rv32ima.h, LICENSE-mini-rv32ima: native reference tests.
- llvm_guest.py, llvm-guest.ll, llvm-guest.o, llvm-guest.bin, llvm-guest.ttf: independent LLVM sample.
- demo.html: browser demonstration, not tested.
- results.json, test-log.txt, execution-evidence.png, SHA256SUMS: measured results and visual evidence.

## Attribution

The included reference header is Charles Lohr's mini-rv32ima, https://github.com/cnlohr/mini-rv32ima, MIT/BSD/CC0 terms per the header; the upstream MIT license file is provided. The font emulator is an independently generated, limited architecture port, not a literal translation of all of mini-rv32ima. The upstream emulator is used as a native comparator; its C code is not embedded in the font.

Related prior projects: Shellvetica (https://eieio.games/shellvetica/) and TTF-DOOM (https://github.com/4RH1T3CT0R7/ttf-doom). This project does not reuse their font data. No claim of first publication or novel patentability is made.
