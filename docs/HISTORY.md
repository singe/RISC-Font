# Development history

## v1.51 · Scriptorium

Added opt-in argument passing, a checked counter, branching, record loops and resumable script snapshots. [The exercise](shell.md) streams 8 KiB through the ordinary shell. The original roadmap listed this milestone as v1.40. Directory and compiler work shipped first.

## v1.50.1 · Hair Trigger

The font reduces the work needed to shape drafts and replay completed commands on a busy sheet. Neon reuses small pixel buffers and batches geometry reads. Its WebAssembly renderer is unchanged. The [typing benchmark](../examples/hair-trigger/README.md) records every ordinary key through ten independent processes per interface.

## v1.50 · Kindling

[Kindling](compiler.md) graduates the compiler preview with signed comparisons, a short-circuit condition and buffered guest streams. [The example](../examples/kindling/README.md) lowers 8 KiB and pipes the result to grep. The disk loader and compiler share image checks and publication. The 8 KiB tests now share one mixed-case fixture. Earlier journals should be reopened with their matching release.

## v1.49 · Fine Editor

[Fine Editor](../examples/fine/README.md) adds a foreground line editor. The journal can replay an unsaved draft, a pending change or a failed write. The original remains readable until the write succeeds. The compiler preview and older csrc journals still work.

## v1.48.1 · Awaiting Input

The live prompt and transcript distinguish shell commands (`$`) from foreground answers (`>`). The download is now `RISCFont-v1.48.1.ttf`, matching `uname -r`. The older Copy filename came from Carbon Copy. The installed family stays **RISC Font** and the sheet format is unchanged.

## v1.48 · Awaiting Input

A [disk program](../examples/input/README.md) can read a line from a later submission. Saving at INPUT preserves the conversation through journal replay. Cancellation and EOF are distinct. The terminal, file and pipe paths share a [read contract](syscalls.md).

## v1.47 · Groundhog Day

[Sheet rollover](bridge.md) adds an export-only slot and constant-stride encoding for packed words. The original Carbon Bridge decoder remains available. The restart suite exercises 1,000 ordered appends and repeated transfers at fixed occupancy.

## v1.46 · Carbon Bridge

The [editor checkpoint](bridge.md) adds snap and restore, printable disk transfers, validated directory and executable metadata, and full-disk redirect rollback. The [restart tests](../examples/bridge/README.md) share the current editor and Carbon regression fixtures. The earlier Carbon Paper reader remains available for its original format.

## Recovered versions

The first ten numbered releases are reconstructed **from the original shipped
ZIP archives**. Relative file paths and all file bytes (including prebuilt
artifacts, evidence and tests) are unchanged at their tags; the archive's
outer directory is omitted. An intermediate Linux-kit delivery and the
standalone v0.7 browser delivery are separately committed and tagged.

These are recovered release snapshots, not a recovered granular edit-by-edit
Git history. Commit dates are the import date, and commit authors are labelled
as an archive reconstruction rather than attributed to a particular person.
No speculative versions, code or historical commit timestamps were created.

| Tag | Original milestone | Recovered source |
|---|---|---|
| v0.1 | First executable RISC-V monitor and glyph display | RISC-Font-PoC.zip |
| v0.2 | 32-bit limb arithmetic, Clang C shell, ROM/RAM | RISC-Font-v0.2.zip |
| v0.3 | ROM app catalogue and guest ABI | RISC-Font-v0.3.zip |
| v0.4 | RFX4 loader and runtime RV32I instruction decode | RISC-Font-v0.4.zip |
| v0.5 | 1 KiB programs, lazy decoder cache, binary files and C runtime | RISC-Font-v0.5.zip |
| v0.6 | Persistent state checkpointed through glyph geometry | RISC-Font-v0.6.zip |
| v0.7 | Guest pipelines, stdin and redirection | RISC-Font-v0.7.zip |
| v0.7-linux-kit | Linux setup and smoke testing | RISC-Font-v0.7-Linux-Kit.zip |
| v0.7-web | Standalone interactive HTML and startup diagnostics | RISC-Font-v0.7-Web.html |
| v0.8 | Three persistent named programs and WASM terminal sources | RISC-Font-v0.8.zip |
| v0.9 | Quoting, expansion, conditionals and native CSS compatibility | RISC-Font-v0.9.zip |
| v1.0 | Saved jobs, pipeline continuation, pause and resume | RISC-Font-v1.0.zip |

At `v0.7-web` the exact standalone HTML supersedes the earlier stateless
demo. The bridge C source and WASM binary were extracted from its embedded
data and the font and payload bytes were verified against the release.
The original standalone generator is not available in that delivery; its
successor is present in the v0.8 archive.

The [provenance manifest](release-provenance.json) records the source artifact
SHA-256, tag commit ID, each file's SHA-256/size and executable flag.
`make history` checks each tagged Git tree against those values.

## Inspect the actual changes

```sh
git log --oneline --decorate --topo-order --all
git diff --stat v0.1 v0.2
git diff v0.3 v0.4 -- build_font.py shell.c rfxpack.py
git diff v0.5 v0.6 -- build_font.py shell.c render.py
git diff v0.8 v0.9 -- build_font.py shell.c web/page.template.html
git diff v0.9 v1.0 -- build_font.py shell.c render.py terminal.py web/page.template.html
git show v0.6:README.md
```

For an exact tagged build without modifying your main working tree:

```sh
git worktree add --detach /tmp/risc-v06 v0.6
```

Or reconstruct an archive from the exact tagged tree:

```sh
git archive --format=zip --prefix=RISC-Font-v1.0/ v1.0 > /tmp/RISC-Font-v1.0.zip
```

The resulting ZIP's directory records, timestamps and compression can differ
from the original delivery; extracted file bytes are the same.
