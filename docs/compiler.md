# Kindling compiler internals

[Manual](README.md) · [Writing programs](programming.md) · [RFX4 format](abi.md)

## v1.50 · From editor to pipeline

Choose **Kindling** in Neon or open [Kindling.txt](../examples/kindling/Kindling.txt) in Qt to start just before compilation. To reproduce the source from scratch on a blank sheet, type each line below including the final semicolon. The prompt changes from `$` to `>` until you quit the editor. A leading colon quotes an editor line. Each single @ becomes a C semicolon and @@ becomes a literal @.

```text
ed l.c;
a;
:int main(){;
:int c=getchar()@;
:while(c!=-1){;
:if(c>='A'&&c<='Z'){;
:c=c+32@;
:};
:putchar(c)@;
:c=getchar()@;
:};
:return 0@;
:};
.;
w;
q;
```

At the shell, try a small input first.

```text
cc l.c -o lower;
echo HeLLo-42 > msg;
cat msg | ./lower;
```

Expect `hello-42`. The supplied sheet also creates /data/big and /tmp using [ordinary commands](../tests/carbon/mixed.py). Run the following on that sheet.

```text
cat /data/big | ./lower | grep hello > /tmp/result;
status;
stat /tmp/result;
fsck;
```

Expect 0, `result 3584 19` and OK. The prefix `./` selects the 584-byte file you compiled. Save the sheet, exit completely, reopen it with the same font and run the pipeline again. Reopening replays edits and compilation.

## One-line source

Select Compile C in the matching Neon page, or open a blank sheet with RISCFont-v1.50.1.ttf for this example.

```text
csrc l.c int main(void){int x=65@while(x-70){putchar(x)@x=x+1@}return x-28@};
cat l.c;
cc l.c -o letters;
./letters;
status;
./letters | lower;
```

Expect ABCDE, 42 and abcde. The condition becomes zero when x reaches 70, before printing F. The file contains ordinary semicolons. The `csrc` writer converts **every** @, even inside strings, because a typed semicolon submits the command. For multiline input use [Fine Editor](shell.md). Only colon-prefixed input lines decode @ and @@ there. The [file decoder](abi.md) also accepts encoded source. Without `-o`, cc writes a.out.

## Language accepted

| Construct | Supported form |
|---|---|
| Entry | One int main() or int main(void) |
| Locals | Initialised int declarations in the outer block, single lowercase letter, no redeclaration |
| Statements | Assignment, return, braced if and while, putchar(expression), puts("literal") |
| Expressions | Optional leading sign, addition and subtraction, one optional signed comparison between sums (`==`, `!=`, `<`, `<=`, `>`, `>=`). In if and while, join up to two expressions with short-circuit `&&` |
| Operands | Declared locals, decimal 0–2047, simple ASCII character literals, getchar() |
| I/O | getchar reads one byte, returning −1 for EOF or failed read. Compiler puts adds a newline |

There is no preprocessor, general function call, array, pointer, else, multiplication or division. Avoid comments and parenthesised subexpressions. This subset cannot compile its own implementation.

## From source bytes to guest code

[kernel/aout.py](../kernel/aout.py) parses the command and reads the source from the guest disk. [tinycc.py](../compiler/tinycc.py) generates TrueType functions at font build time. At runtime function 240 resets the symbol table, checks the entry spelling and starts output after the 16-byte header. Input starts at storage 23400, symbols at 23700 and block records at 23732.

1. The prologue reserves 128 bytes, saves ra at sp + 108 and s0 at sp + 104 and keeps the API pointer in s0. Each letter maps directly to a four-byte stack slot. The expression accumulator is a0 and each new operand uses t1.
2. For `while(x-70)`, the compiler remembers the test PC, emits the subtraction and reserves one instruction for a conditional branch. At the closing brace it emits a backward branch to the test and patches the reserved branch to skip the body on zero. An if only needs the forward fixup. A comparison in a condition branches directly on its operands. Both failure branches of a conjunction share the block exit.
3. `getchar` preserves the partial sum across RS_READ. [Generated RV32I](../compiler/streams.py) asks for a private workspace with RS_WORKSPACE. In a pipeline, s1 and s2 delimit unread bytes at offset 128. The s3 cursor starts at offset zero. Each refill accepts up to 128 bytes and each full output block goes to RS_WRITE. A return or puts flushes the pending tail. Standalone execution keeps terminal reads and writes immediate. Literal output expands into calls to putc. Each character of a string normally consumes four instructions, so even a short source file can overflow the image.
4. The compiler adds a fall-through return of zero and writes an RFX4 header with entry offset zero and equal text and image lengths. Successful publication sets execute permission. Compilation checks the same RFX4 header as standalone and scheduled execution. Disk publication uses the decoder’s allocation checks and preserves an existing file and its permissions on failure. Check compiler output before rerunning.

## Bounds to check first

Allow 256 source bytes, 16 whitespace characters between tokens, 16 terms per sum, eight nested blocks and 64 statement or closing-brace passes. The string loop processes at most 64 characters and the image still has to fit 1,024 bytes. The 16-byte header is separate. An 8 KiB file fits this example. More expensive loops can still exhaust the shared budget. For explicit control over chunk sizes use [chunked external C](../examples/pipeline-stage/lower.c). See [compiler tests](../examples/compiler/test_edges.py) for accepted and rejected cases.

| Compiler message | Status | Action |
|---|---|---|
| `cc: invalid source, unchanged` | 2 | Check syntax, identifiers and limits |
| `cc: source >256, unchanged` | 2 | Shorten the source including newlines |
| `cc: image >1024, unchanged` | 2 | Reduce generated code, especially string output |
| `cc: disk full, unchanged` | 1 | Free blocks or a directory record and retry |

Check `status;` immediately after `cc`. Running the old file can still succeed. A missing source or invalid command uses ordinary shell errors.
