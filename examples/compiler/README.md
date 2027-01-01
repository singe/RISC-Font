# RISC Font v1.45 preview · *Kindling*

Select **Compile C** in [Neon](../../neon/Carbon-Copy-Neon.html), or use Linux Qt with full FreeType hinting.

```sh
copy/with-font python3 copy/editor.py examples/compiler/fixtures/Compiler.txt
```

## First program

Start with a blank prompt. Type each command including the last semicolon.

```sh
csrc h.c int main(){puts("Hello")@return 7@};
cat h.c;
cc h.c;
./a.out;
status;
```

The shell uses a semicolon to submit a command. The csrc file writer replaces each @ with a semicolon, including inside strings. The disk now contains ordinary source text. You can also supply a C file using the existing base64 decoder. The compiler accepts actual semicolons in the file. The default output is a.out. Running it prints Hello and returns 7.

## Generate a loop and pipe the result

```sh
csrc l.c int main(void){int x=65@while(x-70){putchar(x)@x=x+1@}return x-28@};
cc l.c -o letters;
./letters;
status;
./letters | lower;
```

Expect ABCDE, 42 and abcde. The saved demo instead compiles a producer and a filter. The producer prints hello. The filter subtracts 32 from each byte except newline, so feed it lowercase ASCII letters and newlines only.

```sh
cat up.c;
./a.out | ./up > msg;
cat msg;
./a.out | ./up | lower;
fsck;
```

## How the compiler works

[The compiler generator](../../compiler/tinycc.py) emits TrueType functions when building the font. At runtime the hint interpreter reads source bytes, tracks declarations, emits RV32I words and patches relative branches. The existing [file loader](../../kernel/aout.py) writes a checked RFX4 image and sets its execute bit. The same CPU and scheduler used by v1.44 execute it. No external toolchain, browser compiler or editor callback is needed at the prompt.

The single-pass frontend uses a 26-entry symbol table. Locals have stack slots, the accumulator is a0 and t1 holds each operand. Conditional blocks reserve a forward branch and fill the displacement at the closing brace. A while block also branches back to recompute the condition. Calls go through the guest API. This is a compiler written in TrueType instructions, built using Python. It cannot compile itself.

## Supported subset and limits

- One int main() or int main(void). Initialise single-letter lowercase int locals in the outer block. Assignments, return, braced if and while are supported.
- Decimal constants from 0 through 2047, simple ASCII character literals, unary signs, addition, subtraction and one == or != comparison per expression. Up to 16 additive terms per side.
- getchar(), putchar(expression) and puts("literal") are built in. EOF is -1. Strings expand into output instructions, so long strings quickly fill the image.
- No preprocessor, other functions, arrays, pointers, multiplication, division, else or general C library. This prototype recognises a subset and does not implement full C diagnostics.
- 256 source bytes, 128 characters per shell command, up to eight nested blocks, 64 statement or closing-brace passes, up to 16 whitespace characters at a token boundary and 1,024 bytes of generated guest code. The scheduler limits still apply. Byte-at-a-time getchar loops are intended for short inputs.

## Tests

Run `examples/compiler/check.sh` with PyQt5 and Playwright Chromium. Set QT_PYTHON or CHROMIUM as needed. The tests read rendered pixels, compare saved documents, reopen in fresh processes, delete both source files and the prior result, and rerun the compiled pipeline. Separate Qt tests cover nested conditions, branch backpatching, paths, character literals, returning 42 and preserving a previous executable after compiler errors.

[Recorded runs](evidence/) include 116 ordinary keys per editor. Installation and compilation were pasted together. The longest ordinary key was 5.00 ms in Qt. Chromium had one 24.6 ms key. These figures exclude submissions, paste and cold replay.
