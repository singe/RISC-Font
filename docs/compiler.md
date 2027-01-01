# Kindling compiler internals

[Manual](README.md) · [Writing programs](programming.md) · [RFX4 format](abi.md)

**Compiler preview in v1.49.** Select Compile C in the matching Neon page, or open a blank sheet with RISCFont-v1.49.ttf for this example.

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
| Expressions | Optional leading sign, addition and subtraction, at most one == or != between sums |
| Operands | Declared locals, decimal 0–2047, simple ASCII character literals, getchar() |
| I/O | getchar reads one byte, returning −1 for EOF or failed read. Compiler puts adds a newline |

There is no preprocessor, general function call, array, pointer, else, multiplication or division. Avoid comments and parenthesised subexpressions. This subset cannot compile its own implementation.

## From source bytes to guest code

[kernel/aout.py](../kernel/aout.py) parses the command and reads the source from the guest disk. [tinycc.py](../compiler/tinycc.py) generates TrueType functions at font build time. At runtime function 240 resets the symbol table, checks the entry spelling and starts output after the 16-byte header. Input starts at storage 23400, symbols at 23700 and block records at 23732.

1. The prologue reserves 128 bytes, saves ra at sp + 108 and s0 at sp + 104 and keeps the API pointer in s0. Each letter maps directly to a four-byte stack slot. The expression accumulator is a0 and each new operand uses t1.
2. For `while(x-70)`, the compiler remembers the test PC, emits the subtraction and reserves one instruction for a conditional branch. At the closing brace it emits a backward branch to the test and patches the reserved branch to skip the body on zero. An if only needs the forward fixup.
3. `getchar` preserves the partial sum across RS_READ. Literal output expands into calls to putc. Each character of a string normally consumes four instructions, so even a short source file can overflow the image.
4. The compiler adds a fall-through return of zero and writes an RFX4 header with entry offset zero and equal text and image lengths. Successful publication sets execute permission. A rejected compile can leave the previous executable in place. Check compiler output before rerunning.

## Bounds to check first

Allow 256 source bytes, 16 whitespace characters between tokens, 16 terms per sum, eight nested blocks and 64 statement or closing-brace passes. The string loop processes at most 64 characters and the image still has to fit 1,024 bytes. A byte-at-a-time loop can spend the entire command allowance on a long stream. For larger filters use [chunked external C](../examples/pipeline-stage/lower.c). See [compiler tests](../examples/compiler/test_edges.py) for accepted and rejected cases.
