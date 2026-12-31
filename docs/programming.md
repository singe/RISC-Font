# Writing guest programs

[Manual](README.md) · [ABI](abi.md) · [Syscalls](syscalls.md) · [In-font compiler](compiler.md)

## Choose an interface

| Goal | Starting point | Build |
|---|---|---|
| Learn at the prompt | [Kindling](compiler.md) | `cc h.c;` on the preview |
| Ship a standalone program or pipeline stage | [lower.c](../examples/pipeline-stage/lower.c) | Cross-compile to RFX4 and paste |
| Use argc and argv standalone | [crt0.c](../libc/crt0.c) | Add `--crt` and implement `risc_main` |
| Add a permanent paged utility | [stage.h](../userland/tasks/stage.h) | Rebuild the catalogue and font |

## Your first cross-compiled program

Save this as `hello.c` in the repository root.

```c
#include "api.h"

APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    if (api->version != RISC_API_VERSION) return 2;
    api->puts("Hello ");
    api->puts(*args ? args : "world");
    api->putc('\n');
    return 0;
}
```

Use a host with Python 3, Clang with a RISC-V backend and LLD. Run in the host shell.

```sh
python3 tools/rfxpack.py --source hello.c --keep-elf /tmp/hello.elf --output /tmp/hello.rfx
python3 examples/executables/encode.py /tmp/hello.rfx > /tmp/hello.txt
```

Paste the contents of hello.txt into an empty prompt once. It creates pkg.b64, decodes it into hello and sets the execute bit. Use a fresh sheet to avoid overwriting files. Then type

```text
./hello Ada;
status;
./hello Ada | lower;
```

Expect `Hello Ada`, zero and `hello ada`. Save and reopen the document before trying another name. To inspect the executable on the host use `llvm-objdump -d /tmp/hello.elf`. Only the RFX file goes through the encoder.

[tools/build_rom.py](../tools/build_rom.py) supplies RV_CLANG and RV_LLD overrides. Use executable paths or wrapper scripts. The target is riscv32-unknown-elf with -march=rv32i, -mabi=ilp32, -Oz, freestanding compilation and no small-data base. No hosted startup or libc is linked. Even valid C can require missing helpers such as integer division. Inspect undefined symbols and avoid implicit runtime dependencies.

## Build a pipeline

```sh
python3 tools/rfxpack.py --source examples/pipeline-stage/lower.c --output /tmp/lower.rfx
python3 tools/rfxpack.py --source examples/multi-stage/grep.c --output /tmp/grep.rfx
python3 examples/executables/encode.py /tmp/lower.rfx > /tmp/both.txt
python3 examples/executables/encode.py /tmp/grep.rfx >> /tmp/both.txt
```

Paste both.txt in a fresh sheet. Run `echo HeLLo > f;cat f | ./lower | ./grep hello;status;`. Expect hello and zero. For the full 8 KiB test use the [prepared sheet](../examples/multi-stage/fixtures/Pipeline.txt).

A filter should repeatedly read into a small buffer, transform only the returned bytes, check the write count and stop at EOF. [lower.c](../examples/pipeline-stage/lower.c) needs only 64 bytes. [grep.c](../examples/multi-stage/grep.c) needs to remember an incomplete line across reads and yields. It compacts the unfinished suffix into private workspace. It accepts up to 2,047 text bytes before newline, adds a newline on a final unterminated line and returns 0 for matches, 1 for none and 2 for errors. Treat embedded NUL as outside this filter's text contract.

For file-to-file work study [relay.c](../examples/file-api/relay.c). It constructs paths in local arrays, opens the source before truncating a different destination, copies in 32-byte chunks and closes both descriptors. Exercise missing files, empty input, boundary-crossing matches, output overflow and an early consumer before relying on a stage.
