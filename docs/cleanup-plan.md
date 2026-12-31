# Fixture inventory and proposed migration

Inventory at cleanup commit `a614672`. The 264 tracked paths below include reports, inputs and one index. Counts use `git ls-files` with path components named evidence or serial. No moves or deletions are proposed for this repair.

## Offline dependencies

Neon opens offline from the standalone HTML. Rebuilding it also requires the current TTF, checked-in layout module, licenses, JavaScript, templates and sample documents. A recorded run can be a required build input. Keep all of the following in Git until each consumer has moved and a new clone passes without caches.

Run regeneration commands from the root in a disposable full checkout. The scripts overwrite evidence. Historical timing measurements cannot be reproduced exactly. A new run is a new observation.

| Group (files) | Producer and regeneration | Consumers and offline requirement |
|---|---|---|
| evidence/ (32) | Original terminal archive, indexed by [evidence/README.md](../evidence/README.md). Use `make test-full` for comparable new results. Recover originals from Git. | Terminal guide and provenance. Historical only for current builds. |
| carbon/evidence (38) | `carbon/verify.sh` orchestrates unix.py, native/Qt tests, benchmarks, report.py and page.py. test_paper.py emits RFCP samples. test_codec.py and test_budget.py emit budget reports. | page.py embeds cases, unix, glyph-budget, timings and long-times JSON. Native and Qt tests read unix.json. Keep RFCP samples and SHA256SUMS for verification. Keep timing CSVs for report.py. Screenshots and release logs document the run. |
| copy/evidence (19) | `copy/with-font sh copy/verify.sh` writes three trials and runs report.py. | Read and audit phases consume the continued document. The runner compares PNGs and the report reads trial data. Fresh runs produce these intermediates. The Qt guide cites saved results. Keep copy/Pipeline.txt and Prompts.txt separately as build inputs. |
| neon/evidence (37) | `bash scripts/ci.sh neon` runs test.py, UI, mobile, control, catalog and architecture tests. | verify.py reads three engine reports and journals, UI JSON, control and catalog. Required for offline verification. Preserve matching engine snapshots together. |
| examples/compiler/evidence (9) | `sh examples/compiler/check.sh` | Qt Compiler.txt feeds Neon build, verifier and manual. Keep it. Repeated sheets compare replay after removing sources. JSON records timing. |
| examples/multi-stage/evidence (15) | `sh examples/multi-stage/check.sh` | Qt Pipeline.txt feeds Neon and manual checks. verify.py compares journals, byte audits and key samples across engines. Keep the full set for offline checks. |
| examples/pipeline-stage/evidence (13) | `sh examples/pipeline-stage/check.sh` | Qt Pipeline.txt feeds Neon. verify.py reads both engines' reports and sheets. Also keep the separate crossroads/ set for `SPLICE_SUITE=crossroads`. |
| examples/stream-copy/evidence (15) | `sh examples/stream-copy/check.sh` | Qt Relay.txt feeds Neon and the manual. verify.py reads both engines' journals and audit hashes. |
| examples/directory-pipeline/evidence (22) | `sh examples/directory-pipeline/check.sh`, plus the utilities.py and images.py probes described in its README | Qt and browser scripts compare replay and byte audits. Keep the separate top-level Pipeline.txt in this example for Neon and documentation. Results document regressions. |
| examples/file-api/evidence and serial (43) | `sh examples/file-api/check.sh` and repeat with `RESULT_DIR=serial`. The seven pipeline reports record a separate older replay run. | timings.py compares the two passes across relay, probe and stamp. Saved sheets appear in guides. Keep both sets for timing comparisons and relay.txt outside evidence for Neon. |
| examples/upload, executables and paths evidence (7 each) | Run each directory's check.sh. All use upload/test_restart.py with the corresponding mode. | Qt and browser journals are compared by the shell scripts. Guides link examples and reports. Preserve the older pipeline.json summaries as historical records. Neon reads executables/Paste.txt outside evidence. |

## Generated binaries and experiments

| Tracked input | Dependency and gate before considering removal |
|---|---|
| carbon/demo.html | Rebuild with `(cd carbon && python3 page.py)` against the original reports. Run `(cd carbon && sha256sum -c evidence/SHA256SUMS && node test_page.cjs)`. Fresh timing data changes the embedded page. |
| carbon/Carbon136.ttf | `python3 carbon/build.py` uses the shared firmware. Compare with the pinned historical font before native, Qt, checkpoint or page tests. Keep the original when current firmware differs. |
| carbon/fixtures/Redirect127.ttf and pipe-full/Stream120.ttf | test_budget.py and test_codec.py compare the former. test_control.py uses the latter with matching helpers. Preserve both as offline fixtures. The separate Division135 baseline requires the pinned Git object described in [fixtures](../carbon/fixtures/README.md). |
| editor/RISC-Font-v1.4.ttf and experiments/autobank/AutoBank.ttf | Rebuild the editor with `python3 build_font.py --editor` before the AutoBank build and point-cache probes. Compare with the originals and run the [editor checks](../editor/README.md) and [AutoBank experiment](../experiments/autobank/README.md). |
| copy/Copy145.ttf, layout/layout.wasm and neon/Carbon-Copy-Neon.html | Keep all three for offline use. Follow [maintenance](maintenance.md) for hash checks and [layout](../layout/README.md) for the optional WASM rebuild. Retain the blog, manual sources, diagrams, third-party notices, launcher modes and all five Pages routes. |

## Proposed sequence of independent changes

For every step, record file modes, run from a new full clone with no build cache, compare font, journal, ROM, RFX4 and HTML bytes against the preceding commit, then repeat the affected restart and Pages checks. Keep the release tags immutable. Investigate differences before updating pins. Leave examples, neon, layout, docs and experiments at their present locations.

1. **Results and fixtures.** Give evidence writers an output root under ignored results/ and pass it through write, read, audit, report and shell comparison steps. Separate immutable input sheets from measurements. Update neon/build.py, verify.py, scripts/check_docs.py, test links and CI collection together. Archive reports only after removing the last consumer.
2. **Tests and tools.** Move root test drivers to tests/ and builders and rfxpack.py to tools/ in separate commits. Replace assumptions about cwd, sys.path, __file__ and sibling scripts with an explicit project root. Update Makefile, scripts/ci.sh, Pages triggers, manual links, launcher paths and temporary SDK copies. Preserve executable bits. Recheck history and the native oracle.
3. **Headers and runtime.** Move api.h and minicrt.h to include/ and crt0.c and minicrt.c to libc/. Update relative includes in examples, apps, named and utilities, compiler flags, rfxpack.py and scripts/check_docs.py. Keep app.ld and link.ld addresses, startup symbols, syscall numbering and RFX4 headers fixed. Compare ELF sections, ROM manifest and packaged examples.
4. **Compiler and userland.** Extract copy/tinycc.py into compiler/ and group apps, payloads, named, utilities and carbon/tasks under userland/. Update imports, compile_tasks.py, rebuild_ir.py, stage.ld lookup, task discovery and both font builders' one-level RFX4 globs. Preserve ordering, bank identifiers and the compiler preview label.
5. **CPU.** Move rom_pool.py and decode/execute code out of build_font.py into cpu/ without changing the emitter order. Update imports in generators and budget tests. Compare static and dynamic decode, pool.json and ISA results.
6. **Kernel.** Group shell.c, startup.S, carbon firmware, scheduler, disks, paging and copy device handlers under kernel/. Update build_rom.py, firmware subprocess cwd, assembler inputs, linker paths, patch offsets and device tests. Recheck ROM, ABI and 8 KiB restart behavior before touching font generation.
7. **Font.** Consolidate ttasm.py, bits.py, copy generation and carbon layout/codec code under font/. Update Qt imports and launchers, browser asset reads, checksum paths, manual source links and CI comparisons. Preserve the original terminal and editor entry points until all callers migrate. Compare GSUB/GPOS, TTF and offline HTML bytes, then repeat all browser and Qt jobs.
