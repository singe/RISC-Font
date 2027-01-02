# Repository guide

This guide maps the original v1.0 terminal to its current source locations. For the editor OS, start with the [system manual](README.md) and [current source map](maintenance.md). The [history](HISTORY.md) and [provenance](release-provenance.json) record earlier releases.

## Current contributor setup

Clone the project with its history. The Carbon baseline reads two files from the v1.35 commit. For an existing checkout, start at the dependency installation step.

```sh
git clone https://github.com/singe/RISC-Font.git
cd RISC-Font
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/check_docs.py
```

See the [build guide](maintenance.md) and [test dependencies](testing.md) for the editor, native and browser suites. The following sections describe the original terminal.

## Source layout

Run commands from the repository root. The original terminal launchers and the current editor distribution remain available at their previous paths. Historical tags keep their original layouts.

| Path | Purpose |
|---|---|
| `cpu/` | RV32I decode, execution and ROM instruction records |
| `kernel/` | Guest firmware, scheduler, paging, filesystem and journal devices |
| `compiler/`, `userland/tasks/` | Kindling compiler and bundled pipeline tasks |
| `font/build.py`, `font/guide.py`, `copy/` | Current font generator, command help and Qt distribution |
| `experiments/editor/` | Standalone editor probes and generator |
| `font/build_font.py`, `font/ttasm.py`, `font/bits.py` | TrueType VM generator, instruction emitter and bitmap characters |
| `kernel/shell.c`, `kernel/startup.S`, `kernel/link.ld`, `tools/build_rom.py`, `tools/build_guest.sh` | Freestanding guest firmware and ROM build |
| `include/api.h`, `include/minicrt.h`, `libc/minicrt.c`, `libc/crt0.c`, `libc/app.ld`, `tools/rfxpack.py` | Guest ABI, minimal C runtime, application SDK and packer |
| `userland/apps/`, `userland/programs/` | Independently compiled ROM application sources and built images |
| `userland/named/`, `userland/payloads/`, `userland/utilities/` | Separately compiled C applications and shipped RFX4 images |
| `terminal/RISC-Font-v10.ttf`, `terminal/rom.bin`, `terminal/shell.elf`, `terminal/shell.bin`, `terminal/rom-manifest.json` | Checked-in release artifacts needed to reproduce/use the font |
| `terminal/render.py`, `terminal/terminal.py` | Native FreeType transport and CLI |
| `web/` | Thin renderer bridge, embedded WASM, HTML template/builder and browser tests |
| `terminal/demo.html` | Self-contained browser terminal; generated from `web/page.template.html` |
| `tests/terminal/reference.c`, `tests/terminal/mini-rv32ima.h`, `LICENSE-mini-rv32ima` | Native **test-only** oracle, never part of font execution |
| `tests/terminal/`, `tests/carbon/`, `tests/journal/` | Differential suites and boundedness/reproducibility probes |
| `tests/fixtures/` | Genuine saved-state migration samples |
| `evidence/v1.0/` | Original archived test output, logs and benchmarks |
| `docs/`, `tools/`, `Makefile` | Release history, provenance verifier and development commands |

Release binaries are intentionally tracked so a checkout runs without an
RV32 toolchain. Platform-specific native `reference` and transient object
files are regenerated and ignored on main. No history was removed: the
original binaries are still at the release tags.

## On a Linux machine

For a quick browser demo:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open <http://localhost:8000/terminal/demo.html> and run the continuation demo.

For the native CLI/verification (Debian/Ubuntu example):

```sh
sudo apt install python3 python3-venv libfreetype6 build-essential nodejs
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python terminal/terminal.py
make smoke
make verify
make history
```

- `make smoke`: rebuild the native test oracle and run continuation
  transactions and exact native/WASM comparisons using shipped guest binaries.
- `make verify`: run the shell/geometry/budget suite against the shipped font.
- `make history`: verify original file identities across all tagged snapshots.
- `make test-full`: additionally run the cross-compiled ISA, runtime, loader,
  repack, filesystem, checkpoint, pipeline, catalogue, scripts and benchmark
  suites. Requires LLVM Clang/LLD with RV32I support.

The release was tested on stock FreeType 2.13.3. Other FreeType versions or
browser engines may have different instruction limits/configurations.
Never alter native font-protection settings to make tests pass.

The full rebuild requires Clang/LLD (the released toolchain was LLVM 19.1.7).
Set `RV_CLANG` and `RV_LLD` to versioned executables if needed:

```sh
RV_CLANG=clang-19 RV_LLD=ld.lld-19 make rebuild
```

This rebuilds the firmware/ROM, generates the font, then embeds the existing
WASM and RFX4 payload binaries. For individual guest payloads use the
`tools/rfxpack.py` examples in the [terminal guide](terminal.md). For the optional
WASM rebuild, see [web/build_freetype_wasm.sh](../web/build_freetype_wasm.sh)
for the required environment variables: a stock FreeType 2.13.3 source tree,
LLVM 19, WASI sysroot and compiler builtins.

```sh
make web-page
node web/test_wasm.cjs > wasm-results.json
python web/compare_wasm.py
# Or compare to the original recorded release instead:
python web/compare_wasm.py --results evidence/v1.0/wasm-results.json
```

Browser integration tests require Playwright and an installed supported Chromium.
After installing them, serve/capture via `node web/test_browser.cjs` and
`node web/test_native_css.cjs OUTPUT_DIR` following the respective script
arguments. The tests do not require altering browser safety controls.

## Historical archive import into an empty repository

These instructions document the original distribution process. Contributors using an existing clone already have an origin.

Create an empty repository (no generated README, license or .gitignore).
Unzip the delivered archive, then run these commands *inside* its RISC-Font
directory. It already contains the `.git` database and all commits/tags.
Do not run `git init` or re-add the entire source as one new initial commit.

```sh
git status
git log --oneline --decorate --topo-order --all
git config user.name "YOUR NAME"
git config user.email "YOUR GITHUB EMAIL"
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPO.git
git push -u origin main
git push origin --tags
```

The accompanying Git bundle provides another way to restore the history if an
archive utility strips hidden files. For the Docs Pages bundle use
`git clone -b docs-pages RISC-Font-Docs-Pages.bundle RISC-Font`.
That bundle names its tip `docs-pages`. Use `git branch -m main` in the fresh clone before the historical main push above.
When using that fallback, replace the bundle origin using
`git remote set-url origin https://github.com/YOUR-ACCOUNT/YOUR-REPO.git`
instead of adding a new origin.
The archive-import author denotes a reconstruction, not the user's personal GitHub account.

## Licensing and publication

The original release includes the upstream mini-rv32ima license and the
standalone terminal includes its third-party notices. This repository
reconstruction does not impose a new license on the original project code.
Choose the intended project license before public release. See
[third-party notes](THIRD_PARTY.md). This is experimental research software,
not a production sandbox or security boundary.
