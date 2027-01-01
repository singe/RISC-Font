# RISC Font v1.39 · *Directory*

## Try it

Open the [web demo](https://singe.github.io/RISC-Font/) or the downloaded HTML. Choose **Executable files** to start with the cross-compiled `vowels` program in the root directory. Type or paste this line as written. The semicolon runs each command.

```sh
mkdir bin;mv vowels bin;export PATH=/bin;vowels hello;
```

Expect `Vowels: 2`. Select **Save**, quit the entire browser, relaunch it, then choose **Open** and select the downloaded UTF-8 document. Try `vowels AEIOU;` before entering anything else. It should return `Vowels: 5`. No second export or installation is needed.

**Directories & PATH** opens the completed example. The [tested sheet](evidence/qt.txt) also works in Qt or Neon. Use a trusted sheet because opening it replays its commands.

For Linux Qt 5 with FreeType, PyQt5 and full native hinting, run this from the repository root.

```sh
./copy/with-font /usr/bin/python3 copy/editor.py examples/paths/evidence/qt.txt
```

Press End and then Left once. Type at that caret. Use Ctrl+S to save a new copy, quit, then launch with its filename. For a clean start use [Prompts.txt](../../copy/Prompts.txt), paste the complete [vowel counter installer](../../examples/executables/Paste.txt), run `rm pkg.b64;`, then type the four commands above. See the [Qt guide](../../copy/README.md) for stock widget settings.

## Working with directories

- `pwd;` and `echo $PWD;` print the working directory. `cd bin;`, `cd ..;` and `cd /;` navigate the tree. Bare `cd;` returns to the root.
- `ls;` lists names in the current directory. `ls -l /bin;` includes permissions, size and allocated blocks. A leading `d` marks a directory.
- `mkdir lib;mkdir lib/sub;` creates a nested directory. `rmdir` only removes an empty directory outside the working directory's ancestry.
- `mv bin/vowels lib;` moves a file into an existing directory without changing its execute bit. `cp lib/vowels bin;` copies it back. You can rename whole directories, but cannot move a directory beneath itself.
- `echo hello > lib/sub/msg;cat /lib/sub/msg;` writes and reads a file by path. Relative paths start at the working directory. Absolute paths start at the root.

## Finding programs

`export PATH=/bin:/lib;` searches in order. `echo $PATH;` displays the value. Paths are resolved on each invocation so a later move, rename or permission change takes effect immediately. Missing directories are skipped. A non-executable file does not hide an executable later in the search order. If none is runnable and a matching file was denied, the status is 126.

The initial PATH is empty. `export PATH=;` clears it. Use `export PATH=.;` to search the current directory. Nonempty lists support relative and absolute entries, with empty components treated as the current directory. Resident commands take precedence. Explicit paths such as `/bin/vowels hello;`, `bin/vowels hello;` and `./vowels hello;` bypass PATH. Unknown names fall back to the existing guest shell, including the named *Sneakernet* catalogue.

## Implementation and limits

[dirs.py](../../kernel/dirs.py) emits TrueType functions for component lookup, parent traversal and PATH search. Directory records share the disk's 32 entries with regular files. A separate parent link and directory bit preserve the existing file header and block layout. The old guest firmware sees files in the selected directory. Other entries remain occupied so the allocator cannot reuse them. Moving a directory changes its link and basename, leaving descendant records and data blocks in place.

The [file loader](../../kernel/aout.py) receives the resolved record and passes the original arguments to the guest. Both Qt and Neon restore the tree, current directory, permissions and PATH by replaying the same UTF-8 text. The browser uses the previous HarfBuzz and FreeType WebAssembly module. Neither editor resolves paths.

- Seven characters per name, 32 entries total, 64 characters in PATH, 128 characters per command and 101 document slots.
- `export` handles literal PATH assignments. General environment-variable expansion, quoting of pathnames, globbing and `mkdir -p` are outside this release.
- Directory-aware operations include standalone file execution, metadata and block commands, `chmod`, the binary decoders, simple `cat FILE` and `echo ... > FILE` or `>> FILE`. For legacy utilities and complex pipelines, change into the directory first and use leaf names. Executable scripts retain the [v1.38 limits](../../examples/executables/README.md).
- After a rename the old PATH string stays unchanged. Export the new directory name if needed.

## Tests

From the full checkout, run `examples/paths/check.sh` for the write and restart tests and `copy/with-font /usr/bin/python3 examples/paths/test_paths.py` for path edge cases. The restart harness launches separate processes, uses the clipboard for the compiled program, types the commands key by key, checks output pixels and compares the two saved files byte for byte. Tests require Linux PyQt5 and Playwright Python with Chromium. Set CHROMIUM to use a custom executable.

[Raw measurements and saved documents](evidence/) distinguish ordinary typing from semicolon submissions, program installation and initial replay. Key timings include editor rendering and layout, excluding physical display refresh.

### Measurements from this build

| Ordinary typing | Qt 5.15.15 | Chromium 133 |
|---|---:|---:|
| Four requested commands, slowest of 50 keys | 3.27 ms | 9.8 ms |
| First call after restart, slowest of 12 keys | 3.00 ms | 6.9 ms |
| Whole write session, p95 of 69 keys | 3.13 ms | 7.4 ms |
| Whole restart session, p95 of 167 keys | 4.7 ms | 7.7 ms |
| Separate 8 KiB pipeline workload, p95 of 1,373 keys | 4.54 ms | 11.1 ms |

The 20 ms target held for every ordinary key in the requested sequence and first call after restart. Across the two full directory sessions, Qt peaked at 9.32 ms. One later Chromium key reached 55.9 ms. In the separate pipeline write workload one Qt key and four Chromium keys reached 20 ms or more. This is a measurement on shared Linux hardware, with no hard latency guarantee.
