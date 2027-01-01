# Fine Editor · v1.49

Open **Fine Editor** in Neon or launch Qt from the repository root.

```sh
copy/with-font /usr/bin/python3 copy/editor.py examples/fine/Fine.txt
```

[Fine.txt](Fine.txt) is ordinary journal text. It creates hi.c, writes four lines and leaves the editor open at `>`. Type `p;` to inspect the buffer. Submit `c 2;`, then `:puts("Hello@@Neon")@;`. Type `p;` for the draft and `v;` for the original. Use `w;q;` to save and quit. At `$` type `cc hi.c;./a.out;` for Hello@Neon.

See [editor commands and recovery](../../docs/shell.md) and [the implementation](../../kernel/fine.py).

## Reproduce

```sh
sh examples/fine/check.sh
NEON_ENGINE=node sh examples/fine/check.sh
```

The first run uses Qt and Chromium. The second uses Qt and Neon's worker in Node with a substitute DOM. Each phase starts a new process and loads only the predecessor sheet. The drivers read visible pixels, type or paste text and compare saved UTF-8 sheets. The shell's `xxd -p` output is compared with independently encoded bytes, including the last LF.

- Create → edit → discard → reopen → save → verify. Reopen leaves a one-line change pending. The next process supplies the line. The last process compiles and runs the saved program.
- Full → original. Check the original bytes and allocation after abandoning a failed write.
- Full → recover → retry → readback. The disk holds eight 42-block files, a 15-block spare and a one-block original. Grow the original from 4 to 206 bytes. Refuse deletion of the target by an alias. Remove the spare, restart, retry and verify every byte.
- Limits, lines, literals and paths cover capacity, escaping, nested directories, cancellation and a missing final newline.

The test uses disposable sheets. The recovery command deletes a file immediately. Do not run that sequence on a sheet you need.
