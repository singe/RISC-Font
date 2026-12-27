# RISC Font v1.10 Ledger

[Interactive shell](demo.html) · [TrueType font](Ledger110.ttf) · [Qt results](evidence/qt.csv)

Ledger runs the repository's v1.0 RV32I shell inside the font. All commands use the original guest ROM. The new font supplies text input, a live guest checkpoint and historical terminal output. All file operations are on guest memory. There is no Linux process, host filesystem or durable storage.

## First run

Save and open demo.html in a browser. The file includes the font and FreeType. Run the prefilled example. Single commands such as `echo hello` or `ls` also work in the HTML input. Click **Replay glyphs**, then **cat a**. The final answer should still be WORLD. **New session** discards the virtual files.

For an editor test on Linux, install Fontconfig, FreeType and python3-pyqt5. From the repository root run the following in a fresh process.

    ledger/with-font /usr/bin/python3 ledger/try_qt.py

The wrapper selects native full hinting. The launcher sets 40 px and disables wrapping in a stock QPlainTextEdit. No key handler, memory transport or custom renderer runs in the widget. Append these commands continuously on one line. Include the dollar and semicolon. Do not insert spaces between commands or press Return.

    $ls;$echo hello;$write a hello;$cat a;$write a world;$cat a;$ls;

Expect a blank, HELLO, a blank, HELLO, a blank, WORLD and A. Each completed command takes a 32 × 4 display, including silent writes and an empty listing. The line scrolls horizontally. The text remains in the document. Start another process for a new history.

## Commands

| Try in the editor | Effect |
|---|---|
| `$help;$programs;` | Guest help and compiled ROM catalogue |
| `$echo hello;$sum 9;` | Print text and the sum from 1 through 9 |
| `$run fib 8;$run calc 7+3;` | Run compiled guest applications |
| `$set x hello;$echo $x;$get x;` | Set and read a guest variable |
| `$write a hello;$run cp a b;$cat b;$rm b;$ls;` | Create, copy, read, remove and list files |
| `$echo alpha > log;$echo beta >> log;$cat log;` | Redirect and append |
| `$cat log | grep beta;$echo one two | wc;` | Filter guest streams |
| `$false;$status;$false || echo yes;` | Read exit status and branch |
| `$write sc echo scripted;$source sc;` | Run a command from a virtual file |
| `$load args;$args "a b" c;$unload args;` | Install, run and remove a compiled RFX image |
| `$writeln s echo one;$batch s;$resume;$resume;` | Snapshot a script and advance two guest boundaries |

Use `resume` for pending jobs and `cancel` to abandon them. The guest also supports `head`, `true`, input redirection and conditional execution with `&&`. Commands and searches are case sensitive. The 5 × 7 display prints capitals. Check `status` when a command prints nothing.

The build includes the .rfx files in named/, utilities/ and payloads/. The exact input `load NAME` attaches the matching image by filename stem. For example, use `load args`, `load rcat`, `load rgrep` or `load rwc`. The original guest validates and installs the image. It has three named slots. A command sharing a built-in name can be invoked via `run NAME` subject to ROM catalogue precedence. To supply another compiled image, place a uniquely named compatible .rfx in named/ and rebuild both files. There is no external upload or unnamed payload channel in this font. Use named loads and file-backed batch scripts. The original v1.0 demo remains available for host-provided payloads and checkpoint import/export.

## Architecture and limits

* A command body accepts 1–30 printable ASCII bytes excluding semicolon. The leading dollar and terminator do not count. GSUB recognizes complete commands, splits each ASCII offset into two decimal digits and assigns digit positions, command slots and length-specific readers. This fits 100 slots in 63,849 glyphs. The command vocabulary comes from the shell. It needs no per-command ligatures.
* Writers tag each digit with its slot number in twilight points 1–60. The next reader checks every digit, reconstructs the original bytes, loads the 6,336-byte checkpoint and calls the same interpreter used by the original font. A normal guest commit saves the full state, records the input and packs the 128 UART bytes into 64 points. The position advances last. A replay paints the historical UART record without rerunning the guest.
* The first uncommitted position is the only one allowed to advance. A missing digit, out-of-order reader or guest execution failure gives !!. The web renderer also checks a nonprinting success point, so `echo !!` still works. A failed render can require a fresh session. Per-command limits include 8,192 guest instructions and four 32-character rows. Excess output is clipped. The shell retains its guest file, variable and program limits.
* Use a single unwrapped append-only line. Replacing history, clearing and retyping, starting another line, changing size or switching documents is unsupported. A cached bitmap may bypass validation. The journal can only compare historical bytes that the renderer actually supplies. State is tied to renderer lifetime, can be shared by users of the same font face and can disappear on eviction. Use an isolated test process. Long lines can become slow. The results do not establish a general exactly-once guarantee.
* The web page applies the actual GSUB lookups serialized by fontTools, retaining the previous reader as context. It explicitly loads glyphs in a persistent FreeType WASM face, so its scheduling differs from editor caching. Its small JavaScript adapter adds framing for bare commands, reads the hinted outline and paints the dot grid. It contains no guest emulator, file store or shell parser. The WASM ABI and extra exports are pinned to the repository's existing renderer.

## Reproduce

Run in ledger/ with Python 3, fontTools, Pillow, a system Python with Qt5, and Node 20 or newer.

    python3 build.py
    python3 test_native.py
    ./with-font /usr/bin/python3 test_qt.py
    python3 page.py
    node test_page.cjs

The Qt test types one character at a time, then samples actual viewport pixels before and after repaint. All 100 commands passed. The direct FreeType test uses Qt glyph IDs, runs 98 commands, reloads them in reverse with and without writers, then reads two live files. It also tests missing input, conflict rejection, script continuation and compiled programs. The HTML harness ran under Node with DOM and canvas stand-ins, matching the 100 Qt glyph groups and expected outputs. Live browser layout was not tested. This corpus measures shell integration and differs from the earlier grep-only and counter benchmarks.
