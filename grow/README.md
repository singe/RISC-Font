# RISC Font v1.25 · Room to Grow

The release has space for **5,404 additional bytes of distinct RV32I instructions**. v1.24 had eight bytes. Open [the standalone demo](demo.html) and expand **Decoded ROM** to see how instruction reuse affects capacity. Use **Try tally twice** and **Run job** for a full-file example. The [v1.24 shell interface](../jobs/README.md) is unchanged.

## Why it fits

The old font reserved six TrueType storage cells per possible ROM instruction address. The new font uses one cell per address to point at a shared six-cell decoded instruction. The program counter still identifies the original instruction address, so PC-relative jumps and return addresses retain their meaning. Repetition saves storage even across programs.

[The packer](rom_pool.py) keys records on the opcode, registers, immediate limbs and operand mode. It assigns addresses before replacing immediate references with pointers to the record's own operands. All gaps map to a single trapping record. The build checks every index and operand. RAM code still uses the private mutable decode cache. The previous builder paths remain available by omitting `--pool-report`.

| Release storage | Cells |
| --- | ---: |
| Index covering 5,257 instructions and 277 gaps | 5,534 |
| 3,044 distinct records and one trap | 18,270 |
| Total used | 23,804 |
| Remaining across both banks | 9,460 |

The lower bank spans storage slots 24,000 through 39,399. Its index grows with the image. The upper bank spans 46,000 through 63,863. The intervening data, renderer tables and writable cache stay in place. No descriptor can straddle banks. Each additional instruction consumes one index cell plus six cells if its record is new. See [the build report](pool.json).

Instruction fetch and data access have separate mappings. The executable extension starts at 0x6000 and ends at the linked image length, capped at 0xc000. The portion from 0x7800 onward is execute-only. Loads and stores in the numeric range 0x9000–0xbfff still address guest files held in twilight points. This change does not enlarge guest RAM, the 1,524-byte file limit or the 25-slice execution budget.

## Boundary tests

[The test](test_pool.py) builds temporary copies with a sequence of RV32I additions before the compiled upper routine. It checks the rendered uppercase text, a piped tally, file preservation, status and replay. These additions are absent from the shipped font.

| Added code | Result |
| --- | --- |
| 1,351 distinct words (5,404 bytes) | [Executed](evidence/pool-unique.json), three cells left |
| 1,352 distinct words (5,408 bytes) | Build rejected before writing the font |
| 3,170 copies of one word (12,680 bytes) | [Executed](evidence/pool-shared.json), reached the address ceiling |

The larger figure is a synthetic upper bound. Actual growth depends on which records the new program shares, alignment, registration code and any changes to the resident image. The capacity slider models incremental contiguous words. The linker and packer determine whether a specific build fits.

[The binary check](test_records.py) rebuilds both versions and compares the entire guest ROM and manifest byte for byte. It also checks that both released fonts contain their rebuilt base programs. All 168 ordered program tests passed across the small and full files. The recorded [job results](evidence/jobs.json) and [stack checkpoints](evidence/robin.json) match v1.24 byte for byte.

## Native Qt timing

| Workload | Ordinary keys | Median | p95 | Over 20 ms |
| --- | ---: | ---: | ---: | ---: |
| v1.24 original suite | 1,020 | 4.64 ms | 7.37 ms | 0 |
| v1.25 original suite | 1,020 | 4.59 ms | 7.32 ms | 0 |
| v1.25 dynamic jobs | 1,766 | 7.56 ms | 11.52 ms | 4 |

Each figure is from a single run. System load varied and other tests ran concurrently. Treat the small median difference as measurement noise. Qt event timing excludes monitor refresh. Execution is separate. In the [dynamic run](evidence/jobs-keys.csv) the semicolon took 137 ms for the repeated tally and 363 ms for the three case filters.
## Native editor

To use a stock Linux Qt 5 text widget, run from this directory

    ./with-font /usr/bin/python3 try_qt.py

The launcher sets 40 px full native hinting, kerning, WrapAnywhere and an 884 px window. It places the caret once. Type a semicolon to commit, without pressing Return or editing history. The native editor does all shaping and painting. Other renderers can differ in state lifetime, hint execution order and caching. The web page applies the font's GSUB rules, executes the same TTF in FreeType WASM and reconstructs the tiles in canvas. Its draft and cursor are previews.

## Reproduce

Use Python 3.10+, fontTools, Pillow, system PyQt5, Fontconfig, FreeType, GNU tools and Node 20+. The assembler links the pinned ROM included in the repo. Run tests from this directory. Timing runs replace recorded CSVs.

    python3 build.py
    python3 test_records.py
    python3 test_pool.py
    python3 unix.py
    ./with-font /usr/bin/python3 test_qt.py
    for t in continuous filenames unix import full distinct; do ./with-font /usr/bin/python3 test_qt.py "$t"; done
    python3 test_native.py
    python3 test_volume.py
    python3 test_timeslice.py
    python3 test_pipeline.py
    python3 test_control.py
    python3 test_pressure.py
    python3 test_context.py
    python3 test_robin.py
    python3 test_jobs.py
    ./benchmark baseline
    ./benchmark grow100
    ./with-font /usr/bin/python3 test_capacity.py capacity
    ./with-font /usr/bin/python3 test_capacity.py long
    ./with-font /usr/bin/python3 test_capacity.py processing
    ./with-font /usr/bin/python3 test_capacity.py pipeline
    ./with-font /usr/bin/python3 test_capacity.py pressure
    ./with-font /usr/bin/python3 test_capacity.py context
    ./with-font /usr/bin/python3 test_capacity.py robin
    ./with-font /usr/bin/python3 test_capacity.py jobs
    python3 report.py
    python3 page.py
    node test_page.cjs

The Node test exercises the inline HTML script and FreeType WASM using DOM and canvas stand-ins. It does not check visual layout in a live browser.
