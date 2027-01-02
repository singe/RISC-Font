# Maintainer guide

[Manual](README.md) · [Architecture](architecture.md) · [Testing](testing.md)

## Reproduce the editor build

Use a clean checkout of the intended branch with Python 3 and fontTools. The repository contains the linked base firmware, utility binaries and WebAssembly renderer. A normal font build reuses those inputs.

```sh
python3 font/build.py
(cd copy && sha256sum -c SHA256SUMS)
python3 neon/build.py
python3 neon/verify.py
git status --short
```

[font/build.py](../font/build.py) asks [firmware.py](../kernel/firmware.py) to extend rom.bin, runs [build_font.py](../font/build_font.py) with the editor feature flags, then assembles document handling, device functions, glyphs and layout tables. Inspect [pool.json](../copy/pool.json) and [banks.json](../copy/banks.json) alongside the font. [Neon](../neon/build.py) embeds the approved font, [layout.wasm](../layout/layout.wasm), example documents and UI. A changed font triggers a hash assertion. Verify the change before updating the pins in the builder, [verifier](../neon/verify.py) and [checksum list](../copy/SHA256SUMS).

## Change the right layer

| Change | Files and obligations |
|---|---|
| Command spelling or usage | [guide.py](../font/guide.py), [command tables](commands.md), parser and dispatch. A guide entry alone implements no behaviour. |
| Streaming options | [jobs.S](../kernel/jobs.S), [filters.S](../kernel/filters.S), [tools.S](../kernel/tools.S), [streams.S](../kernel/streams.S). Check fallback forms, file operands and exit codes. |
| Path-aware command | [paths.py](../kernel/paths.py), [dirs.py](../kernel/dirs.py), [disk.py](../kernel/disk.py). Test duplicate leaf names and relative paths. |
| Guest service | [api.h](../include/api.h), [minicrt.h](../include/minicrt.h), [shell.c](../kernel/shell.c), [stage.S](../kernel/stage.S). Preserve existing numbers and audit ROM patch locations. |
| CPU operation | [Static decode](../cpu/isa.py), [dynamic decode and execution](../cpu/execute.py), [record packing](../cpu/rom_pool.py), plus the [assembler](../kernel/firmware.py). Compare both decode paths. |
| Font input or display | [layout.py](../font/layout.py), [alphabet.py](../font/alphabet.py), [editor build](../font/build.py). Retest cold replay, drafts, wrap boundaries and repaint. |
| Browser renderer | [layout.c](../layout/layout.c), [compile.sh](../layout/compile.sh), [runtime.js](../layout/runtime.js). Keep command semantics in the font. |

## Add a permanent C utility

1. Add a lowercase alphanumeric name in userland/tasks with a .c suffix. Export the same function name using [stage.h](../userland/tasks/stage.h). It receives read and write callbacks, a null-terminated argument vector excluding command and file operands, and 1,792 private scratch bytes. Drain input even on early error.
2. Run `python3 userland/compile_tasks.py` with Zig or the RVCC override. [The compiler driver](../userland/compile_tasks.py) rebuilds every C task. It links at 0 and 4096 and requires identical text, rejecting address dependence, relocations and extra allocated sections. Review unrelated binary changes for toolchain drift.
3. The registry discovers .c and .ll names. Check reserved aliases, operand rules and generated dispatch. The resident .S files use the project's whitespace-separated assembler syntax. For example `lw t0 sp 4` loads from sp + 4. The .ll inputs follow the separate [IR rebuild path](../userland/rebuild_ir.py).
4. Update help, path classification and tests. Rebuild and inspect page table space, instruction pool and font size. Exercise the utility alone and in each pipeline position.

## Change the base or ship a build

[tools/build_rom.py](../tools/build_rom.py) and [link.ld](../kernel/link.ld) define the historical base. Before replacing it, disassemble both versions and reconcile every address in the [patch map](kernel.md), including caller return tests and hard-coded guest data. Regenerate the manifest. A matching hash alone cannot validate a relocated patch.

Tag each release so older journals can be opened with the corresponding font. Retrieve earlier fonts from their tags, for example `git show 10a6c477c06bb23a8313a7e7fdcbd3418435225a:copy/Copy144.ttf > /tmp/Copy144.ttf`. Update version strings, launcher, examples, hashes and measured evidence together.

## Maintaining disk transfers

Keep the [format](bridge.md), [emitter](../kernel/bridge.py) and [checkpoint tests](../examples/bridge/README.md) together. The first three words identify the format and check its contents. Bump the version on an incompatible change and retain a reader or document the migration. Preserve Bridge.txt for compatibility. Refresh Tree.txt from the tree write test only after reviewing its diff. The compiler CI job also exercises the bridge in Qt and Chromium. Run `sh examples/bridge/regressions.sh` to check current-font compatibility.

## Publish the manual

Edit the Markdown on main. When adding a chapter, include its filename stem in CHAPTERS in [the checker](../tools/check_docs.py) and add a link from the [manual index](README.md). No generated manual needs to be committed.

The [Pages workflow](../.github/workflows/neon-pages.yml) rebuilds on changes to Markdown, docs, the manual scripts, the workflow, the blog or the Neon HTML on main. It checks the source, renders with Pandoc, [validates the resulting links](../tools/check_pages.py) and publishes the manual to [Pages](https://singe.github.io/RISC-Font/docs/) alongside the matching demo and blog. The workflow updates gh-pages without replacing unrelated files, requests a Pages build and compares five live responses with the expected Git blobs. A failure during generation leaves the previous deployment intact.

For a local check with Python 3 and Pandoc, run

```sh
python3 tools/build_manual.py /tmp/manual.html --pages-ref "$(git rev-parse HEAD)"
python3 tools/check_pages.py /tmp/manual.html
```

For a manual retry use Actions → Publish Neon → Run workflow on main. Review the job summary for the verified URLs. The workflow reads the latest main when it starts.

Run `python3 tools/check_docs.py` when changing the manual. With Pandoc installed, `python3 tools/build_manual.py /tmp/manual.html` builds the reader. Regenerate diagrams from docs/figures with Graphviz using `dot -Tsvg machine.dot -o machine.svg` and likewise for tasks.

## Journal changes

Edit [layout.py](../font/layout.py) first for slot geometry and version numbers. Keep old transfer fixtures readable, check the reserved slot and exercise both renderer paths using [the shared rollover workload](../examples/bridge/rollover.py). Record the commit and font digest with fresh results. Compare successive sheets at constant occupancy separately from growing disks.

## Shaping and timing changes

Keep temporary glyphs after the permanent glyph IDs. Check the glyph count against the TrueType limit and compare the shaped IDs at chunk, draft and journal boundaries. Run [Hair Trigger](../examples/hair-trigger/README.md) against the same TTF embedded in Neon. Keep the cold process samples and report target misses separately from the regression check.

## Fine Editor ownership

[Fine Editor](../kernel/fine.py) runs as a standalone font builtin. Its state occupies 401 twilight coordinates in the idle CPU frame (eight control slots, 129 for the path and 256 for text) plus one active flag outside that frame. It reuses the foreground line decoder and the 1,040-byte loader window to validate a proposed edit before replacing the buffer. No CPU continuation can run concurrently. The existing directory resolver, csrc publication path and disk unlink routine handle filesystem changes. Keep csrc for older journals and test its different @ conversion separately. The Qt and Neon drivers share prompt checks and the punctuation fixture.

## Kindling

Keep the source bound in [tinycc.py](../compiler/tinycc.py) aligned with Fine Editor and use [isa.py](../cpu/isa.py) for payload limits. The compiler, standalone loader and pipeline loader share the RFX4 header check. Decoded files and compiled files share the allocation and write path. Only successful compilation grants execute permission automatically.

The current editor has its own continuation count in layout.py. Preserve the historical Carbon glyph geometry when changing it. Rebuild both the font and Neon, then run the [compiler restart suite](../examples/kindling/README.md). The mixed-case fixture is shared with the single-stage and multi-stage upload suites.

### Scriptorium

[script.py](../kernel/script.py) emits TrueType instructions. It uses the old inline file gap between the session header and unnamed program image. Keep the layout assertion when changing checkpoints. Each continuation runs either a statement or a suspended guest slice. Only the outer submission publishes a journal entry. Both paths use the same guest reset and ordinary command dispatch in [build.py](../font/build.py). Keep the original saved-job parser for unflagged calls, which have different pipeline and stepping rules. Run [the restart checks](../examples/scriptorium/README.md) when changing either path.
