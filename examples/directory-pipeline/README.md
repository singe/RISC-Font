# RISC Font v1.40 · *Crossroads*

Open **Cross-directory pipeline** in the [Neon demo](../../neon/Carbon-Copy-Neon.html). In Linux Qt with PyQt5, use the same UTF-8 sheet from the repository root.

```sh
./copy/with-font python3 copy/editor.py examples/directory-pipeline/Pipeline.txt
```

Press Ctrl+Home, End, then Left once in Qt. Type a literal semicolon to submit. The sheet already contains the fixture, the completed pipeline and a filesystem check. Repeat it to exercise replacement of an existing target.

```sh
cat /data/big | lower | grep hello > /tmp/result;
status;
stat /data/big;
stat /tmp/result;
fsck;
```

Expect status 0, `big 8192 43`, `result 3584 19` and `OK`. The last number is the count of 192-byte blocks. Save as plain UTF-8, quit the entire application and reopen the saved text with this font. The document records the commands that rebuild the filesystem. The initial sheet uses 72 of 101 slots.

For a small example on a **new** sheet, paste this single line.

```sh
mkdir data;mkdir tmp;echo HeLLo > /data/big;cd tmp;cat ../data/big | lower | grep hello > result;cat /tmp/result;pwd;
```

The result is `hello`, and the working directory stays `/tmp`.

## How it works

The original RV32I firmware expects seven-byte names. Switching directories for one command breaks down when the source and destination have different parents. The [font's operand scanner](../../kernel/paths.py) identifies the file positions in a submitted command, preserving literal arguments like `grep a/b`, `tr / _` and `sed s/a/b/g`. It resolves each path against the same working directory using the existing directory walker.

For a remote file the font substitutes a private, one-byte name. Reads of that record's name field expose this alias to the guest while the block addresses stay unchanged. Repeated references to an existing record use the same alias, preserving the guest's same-file checks. Two files with identical leaf names under different parents remain independent. The binding survives page faults and suspension. When the guest finishes, the font attaches newly created records to their requested parents, restores the typed line and drops the bindings. Directory operations and binary decoders already use the directory walker directly.

The Qt widget and web layout engine do no shell work. The web demo embeds the same TTF and the existing HarfBuzz and FreeType WebAssembly module.

## Scope

- Existing shell syntax, up to three pipeline stages, 128 characters per command, seven characters per path component, 32 records including directories and at most eight bindings per command. Create parent directories first. An ordinary missing input can still leave a redirected output empty under the original shell's truncation rules.
- Path handling covers the supplied utility command lines, including ROM and loadable programs, and `<`, `>` and `>>`. Literal string commands keep their operands. Shell variables and program names retain their existing lookup rules.
- This is a command-line adapter. Arbitrary filenames constructed inside user C code or nested guest scripts still encounter the flat guest ABI. No new quoting, globbing or POSIX filesystem API is implied.

## Verification

```sh
python3 copy/build.py
python3 neon/build.py
python3 neon/verify.py
copy/with-font /usr/bin/python3 examples/directory-pipeline/utilities.py
copy/with-font /usr/bin/python3 examples/directory-pipeline/images.py
ENGINE=chromium examples/directory-pipeline/check.sh
```

Use the existing build environment, Linux Qt 5 with full hinting and Python Playwright. Set CHROMIUM to an executable if required. The tests read rendered Qt pixels and browser canvas pixels. Write, reopen and audit use separate processes. Reopen repeats the pipeline and saves a continuation. Audit independently opens the original saved document, uses dd and cat to read all 11,776 bytes in sections and checks against the fixture and host tr and grep. The two editors must save identical original and continued documents.

The [measurement files](evidence/) separate key-to-render latency from submission. The full write run includes 1,462 ordinary keys, of which 48 are in the pipeline itself. Local process scheduling affects the tail. A percentile under 20 ms does not guarantee every key meets that deadline.

| Write run | Median key | p95 key | Keys ≥20 ms | Slowest pipeline key | Pipeline submission | Cold reopen |
|---|---:|---:|---:|---:|---:|---:|
| Qt 5.15.15 | 3.79 ms | 5.70 ms | 1 | 7.28 ms | 1.474 s | 5.25 s |
| Chromium 133 | 5.70 ms | 11.90 ms | 5 | 14.00 ms | 1.470 s | 3.61 s |

The slowest keys across the entire write run took 29.84 ms in Qt and 109.10 ms in Chromium. Reopen and audit p95 reached 7.42 and 9.20 ms in Qt, 14.30 and 15.10 ms in Chromium. These are Linux measurements using an offscreen QPlainTextEdit and headless Chromium. They exclude physical display scanout.
