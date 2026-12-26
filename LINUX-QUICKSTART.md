# RISC.ttf v0.7 — Linux test kit

This kit contains the original shipped v0.7 font and project files, plus Linux
setup and a smoke test. It does not change the font. Test platform: 64-bit
Debian GNU/Linux 13, stock FreeType 2.13.3, Python 3.12.16.

**No desktop environment, root shell, QEMU, RISC-V hardware or installed
RISC-V compiler is needed to execute the included font.** Do not install the
experimental TTF into the system font directory. Use the local renderer in a
nonprivileged test VM/container; this is not a security sandbox.

## 1. Install dependencies

On Debian, Ubuntu or Kali:

    sudo apt update
    sudo apt install -y python3 python3-venv python3-pip libfreetype6 unzip

On Fedora:

    sudo dnf install -y python3 python3-pip freetype unzip

On Arch:

    sudo pacman -S --needed python python-pip freetype unzip

Package names apply to the indicated distributions. Use a normal updated
distribution; FreeType version 2.13.3 was tested, other versions may behave
differently. The setup installs two PyPI dependencies (fonttools, Pillow)
in a local virtual environment. Internet access to the distribution packages
and PyPI (or equivalent configured mirrors) is needed for first-time setup.

## 2. Extract and run

Download the Linux kit ZIP onto the box (or copy using scp). From the directory
containing the archive:

    unzip RISC-Font-v0.7-Linux-Kit.zip
    cd risc-font-v07
    sh setup-linux.sh
    .venv/bin/python terminal.py

The setup verifies the original TTF SHA-256 and runs a compiler-free smoke test
before printing the launch command. On a box where Pillow and fontTools are
already installed, use `sh setup-linux.sh --system-python` and
`python3 terminal.py`. To run manually:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python smoke-linux.py

The smoke test runs 12 actual FreeType transactions and an unhinted control,
and saves smoke-output.png. It never calls the native reference emulator.
Every transaction opens a new FreeType face.

## 3. Try it interactively

After `.venv/bin/python terminal.py`, enter these lines at the risc> prompt
(do not paste the prompt itself or the output lines):

    echo HELLO
    run fib 8
    writeln a FIRST
    writeln a SECOND
    cat a
    head -n 2 a | wc
    cat a | grep FIRST | wc
    grep SECOND < a > b
    cat b

Expected: HELLO, Fibonacci values, FIRST/SECOND, 2 2 13, 1 1 6, SECOND.
The terminal also shows render time and 2304 checkpoint bytes.

Now run an independently compiled RV32I executable from the included RFX4
images in the middle of a pipeline:

    :payload utilities/grep.rfx
    load
    :payload -
    cat a | exec FIRST | wc
    :save session.bin
    :quit

Expected: LOADED and 1 1 6. The host-only :payload - clears redundant
transport, not the guest executable. Resume in another process:

    .venv/bin/python terminal.py --state session.bin

Try `cat b` and `cat a | exec FIRST | wc` again.

## 4. Render without the interactive terminal

    .venv/bin/python render.py 'echo HELLO' --out hello.png
    .venv/bin/python render.py 'echo HELLO' --no-hint --out no-hint.png

The first bitmap contains the output, the second has the unprocessed glyph
outline. This is a useful control for the execution mechanism. If headless,
copy the PNG files back to your laptop.

## 5. Optional: full development and differential tests

The supplied binary runs without a compiler. For building new RV32I guests
and independently checking output and checkpoint bytes, install host GCC and
a Clang/LLD toolchain. The firmware was built with Clang 19.1.7; compiler
versions can change code size and therefore resource/budget usage.

On Debian 13 (or another release offering LLVM 19):

    sudo apt install -y build-essential clang-19 lld-19
    export RV_CLANG=clang-19
    export RV_LLD=ld.lld-19

If your distribution does not package LLVM 19, its available clang and lld
may work, but have not been verified. Use `command -v clang` and
`command -v ld.lld` to confirm before setting RV_CLANG/RV_LLD accordingly.
On Fedora use its LLVM packages (e.g. clang, lld, gcc).

Activate the venv. The reference C executable is a separate test oracle, not
part of the terminal. The following tests do not need to rebuild the guest
ROM from C sources; verify.py rebuilds the TTF from the supplied ROM.

    . .venv/bin/activate
    python verify.py
    python isa_tests.py
    python runtime_tests.py
    python repack_test.py
    python fs_tests.py
    python session_tests.py
    python pipe_tests.py
    python bench.py

For a quick check of the shipped font using native differential tests, without
regenerating it:

    gcc -O2 -Wall reference.c -o reference
    python verify.py --existing-font
    python session_tests.py
    python pipe_tests.py

The last two compile fresh RV32I guest probes. All logs and JSON test reports
from the original v0.7 release are included.

### Rebuild the guest ROM and font from source

Preserve the shipped version before rebuilding (optional):

    cp RISC-Font-v07.ttf RISC-Font-v07-shipped.ttf
    sh build_guest.sh
    python build_font.py

This step is not necessary to run the PoC. ROM sizes are deliberately tight;
if alternative compiler versions produce a ROM overflow, use the tested
Clang/LLD version. The shipped-file checksum check will naturally differ
if you intentionally change the font.

### Build a genuinely new executable after the font has been built

For example, a minimal stdin/stdout filter:

    cat > myapp.c <<'C'
    #include "minicrt.h"
    int risc_main(const struct RiscAPI *api, int argc, char **argv) {
        (void)argc; (void)argv;
        unsigned char buf[R_FILE_CAPACITY];
        int n = r_read(api, R_STDIN, buf, sizeof(buf));
        if (n < 0) return 1;
        for (int i=0; i<n; i++)
            if (buf[i] >= 'a' && buf[i] <= 'z') buf[i] -= 'a'-'A';
        return r_write(api, R_STDOUT, buf, (u32)n) == n ? 0 : 1;
    }
    C
    python rfxpack.py --crt --source myapp.c --output myapp.rfx --keep-elf myapp.elf
    python terminal.py --payload myapp.rfx

Inside the shell:

    load
    :payload -
    echo hello | exec | grep HELLO

Expected: HELLO. This compiles an independent application without changing
the font; there is still only one loaded executable slot. The visible glyph
uses uppercase screen patterns, so grep (case-sensitive guest data) is the
control that proves case conversion actually happened.

## Troubleshooting

- **FreeType not found**: install the distribution's FreeType runtime
  package and run `ldconfig -p | grep freetype`. If necessary set
  `FT_LIBRARY=/absolute/path/to/libfreetype.so.6` (use the actual path
  from your system). The renderer uses ctypes to load the system library;
  Pillow is only used to save the resulting bitmap.
- **ModuleNotFoundError**: use the Python in the venv or install
  requirements.txt with the same interpreter that launches the terminal.
- **FT error 0x8b**: the native font interpreter rejected the workload;
  try a shorter command, split transactions or clear selected payload
  with :payload -. Check actual FreeType version in the smoke test.
  Do not patch out native interpreter protections.
- **No checkpoint committed**: a failed or incomplete guest render did not
  commit state. The terminal keeps the previous checkpoint.
- **No image/bad image**: use an included .rfx payload and issue load
  before exec. An ELF file is not an RFX4 image.
- **Bad state**: use only checkpoints from a trusted session. State is a
  raw, unauthenticated 2304-byte snapshot.
- **Lowercase looks uppercase**: the on-screen 5x7 glyph patterns are
  uppercase; file and pipe bytes are case-sensitive. The guest display is
  limited to 32 x 4 characters; output can be clipped.

The tested path uses Linux x86-64 and system FreeType 2.13.3. This does not
establish compatibility with every FreeType release or CPU architecture.
