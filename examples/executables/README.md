# RISC Font v1.38 · *a.out*

The shell now runs a program straight from a file. You can copy a binary, remove the original, and run the copy. The guest still has a flat filesystem, so `./` selects a file in that filesystem. There are no directories or PATH lookup.

## Try it

Open the [Neon demo](https://singe.github.io/RISC-Font/) and choose **Executable files** to see a program already on disk. For a separate example, choose **New** and paste the entire line from [Words.txt](Words.txt) into the empty prompt. In Qt, open [Prompts.txt](../../copy/Prompts.txt) with [RISCFont-v1.48.1.ttf](../../copy/RISCFont-v1.48.1.ttf) using the [Qt settings](../../copy/README.md). Place the caret with End then Left before pasting.

The paste writes Base64 to `pkg.b64`, decodes the 160-byte program into `a.out` and sets its execute bit. Success is silent. Only use trusted text and programs. Pasting replaces the named files, and opening a saved sheet replays the commands.

```sh
rm pkg.b64;
ls -l;
./a.out one two three;
```

Expect `-rwx a.out 160 1` and `Words: 3`. Save the UTF-8 document, quit the process and reopen it. Try the following one at a time.

```sh
./a.out;
status;
cp a.out count;
rm a.out;
./count hello again;
chmod -x count;
./count hello;
status;
```

The first call counts zero words and returns 1. The copy counts two words. Removing its execute bit produces `Permission denied` and status 126. A missing file returns 127. A malformed executable returns 126.

[Paste.txt](Paste.txt) carries the [vowel counter](../../examples/upload/count.c) used in Neon Help. Try `./vowels Johannesburg;` to get four. Both examples work without a specialised editor. The browser embeds the same font with the existing HarfBuzz and FreeType WebAssembly layout engine.

## Write a script

```sh
echo #!/bin/sh > go;
echo echo hello >> go;
chmod +x go;
./go;
```

The first line must be exactly `#!/bin/sh` followed by LF. The body runs through the font's existing shell grammar. It accepts up to 128 ASCII bytes, without positional arguments or nested file execution. This is a small shell with Unix-style syntax. It does not invoke a host shell.

## Cross-compile

From the repository root with Python 3, Clang with the RV32I target and LLD installed, run

```sh
python3 tools/rfxpack.py --source examples/executables/words.c --output /tmp/words.rfx
python3 examples/executables/encode.py /tmp/words.rfx --name a.out > /tmp/Words.txt
python3 examples/executables/encode.py /tmp/words.rfx --name words --hex > /tmp/Hex.txt
```

Paste one generated line into the prompt. The checked-in [word counter](words.c) was compiled separately using the Clang and LLD in Zig 0.13.0. As in [v1.37](../../examples/upload/README.md), the executable format is RFX4 with a 16-byte header and up to 1,024 bytes of RV32I code and read-only data. Ordinary Linux ELF binaries cannot run here.

## What happens inside the font

1. Ordinary `echo`, `>` and `>>` create the encoded file. The new decoder forms are `base64 -d SRC > DST;` and `xxd -r -p SRC > DST;`. These are standalone commands with single spaces. They accept wrapped text, up to 3,072 input bytes and 1,040 output bytes. They validate input and capacity before replacing a different destination file. Decoding clears its execute bit. The encoder uses `pkg.b64` or `pkg.hex`. Large hex transfers also use and remove `pkg.2` to stay within the 1,524-byte redirection buffer.
2. `chmod +x FILE;` and `chmod -x FILE;` change a single per-file execute flag. `ls -l;` shows mode, name, length and number of 192-byte blocks. Read/write access is fixed. A rename keeps the flag, a copy inherits it, and removal clears it. The disk supports 32 entries with names up to seven characters each.
3. For a standalone `./FILE [ARGS];`, the [font loader](../../kernel/aout.py) looks up the directory entry and checks permission and format. For RFX4 it verifies the image size, code length, alignment and entry offset, then borrows the unnamed execution bank for the guest's existing `exec` path. The CPU activates the overlay at 0x2800. The return code becomes the shell status. The font clears the temporary catalogue entry when the command finishes. The three named legacy slots are independent.
4. Only the original commands and display markers are saved. Opening the document reconstructs the disk and execute bits. Older `install`, `data`, `commit` and `load` journals remain supported. Each sheet still has 101 slots. Use a fresh sheet for large transfers.

## Verification

Run `examples/executables/check.sh` for the Qt and Chromium restart tests. It uses the same process-isolated clipboard harness as `examples/upload/check.sh`. The host reads rendered pixels and compares saved text byte for byte. Use the dependencies in the Qt and Neon guides. Set CHROMIUM for a custom browser path.

```sh
for case in errors banks max hex status words; do
    copy/with-font /usr/bin/python3 examples/executables/test_files.py "$case"
done
```

The [evidence](evidence/) includes both saved sheets, key timings and the separate 8 KiB pipeline measurements. Timing excludes display refresh, paste, document loading and semicolon submissions. The 20 ms target is met at the 95th percentile. Individual slower keys occurred.

| Ordinary typing | Qt 5.15.15 p95 | Chromium 133 p95 |
|---|---:|---:|
| Create program and script, 96 keys | 3.44 ms | 7.7 ms |
| Reopen, execute and modify files, 131 keys | 2.73 ms | 8.0 ms |
| 8 KiB workload, 1,373 keys | 4.45 ms | 12.9 ms |

Across the two file sessions Qt peaked at 5.92 ms. Chromium had one key at 21.5 ms. The separate pipeline write run had one Qt key and ten Chromium keys at or above 20 ms. The pipeline input and 3,584-byte result were read back and compared against the reference in both engines.
