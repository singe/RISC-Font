# RISC Font v1.51 · *Scriptorium* · Neon

Open [Scriptorium.txt](../examples/scriptorium/Scriptorium.txt) and follow the [report exercise](../docs/shell.md). Use `resume;` at each pause or `cancel;` to stop.

The top prompt shows who receives your line. At `>` reply to the running program. At `$` enter a shell command. The font draws both symbols.

[Hair Trigger](../examples/hair-trigger/README.md) · Open [Typing.txt](../examples/hair-trigger/Typing.txt), type `cat f | lower;` and expect `hair trigger`. Save and reopen to replay the journal.

[Fine Editor](../examples/fine/README.md) · Open [Fine.txt](../examples/fine/Fine.txt). Type `p;` to print hi.c, `c 2;` to change line 2, then `:puts("Hello@@Neon")@;`. Save with `w;q;` and run `cc hi.c;./a.out;`.

[Awaiting Input](../examples/input/README.md) · Open [Awaiting.txt](../examples/input/Awaiting.txt) with RISCFont-v1.51.ttf. Answer the first prompt with `one | two;`, save and reopen in a fresh process. Type `hello;status;` for hello, done and 0.

[Groundhog Day](../docs/bridge.md) · Save a completed sheet, type `roll;` and transfer the displayed rows to a fresh process. Keep the old file until its replacement reopens and verifies. Slot 102 is reserved for this command.

[Carbon Bridge](../docs/bridge.md) · Open [Bridge.txt](../examples/bridge/fixtures/Bridge.txt) and run `/bin/a.out;status;` for hello and 7. Use `snap;` to display a small disk as transfer rows.

[In-font C compiler](../examples/compiler/README.md) — try `csrc h.c int main(){puts("Hello")@return 7@};cc h.c;./a.out;status;` or open the [saved compiler sheet](../examples/compiler/fixtures/Compiler.txt).

[Multiple C stages](../examples/multi-stage/README.md) — run `cat /data/big | ./lower | ./grep hello > /tmp/result;` on the [saved Tandem sheet](../examples/multi-stage/fixtures/Pipeline.txt).

[C pipeline stages](../examples/pipeline-stage/README.md) — run `cat /data/big | ./lower | grep hello > /tmp/result;` on the [saved Splice sheet](../examples/pipeline-stage/fixtures/Pipeline.txt).

[8 KiB C copy](../examples/stream-copy/README.md) — run `./relay big;` on the [saved relay sheet](../examples/stream-copy/fixtures/Relay.txt).

[Guest C filesystem ABI](../examples/file-api/README.md) — try `./relay note;` on the [saved C program sheet](../examples/file-api/evidence/relay/qt.txt).

[Cross-directory pipeline](../examples/directory-pipeline/README.md) — run `cat /data/big | lower | grep hello > /tmp/result;` on the [saved 8 KiB sheet](../examples/directory-pipeline/Pipeline.txt).

[Use directories and PATH](../examples/paths/README.md) with `mkdir bin;mv vowels bin;export PATH=/bin;vowels hello;` on the Executable files sheet. The saved [Directory example](../examples/paths/evidence/qt.txt) is ready to run in either editor.

[Run executable files and scripts](../examples/executables/README.md) with `chmod +x` and `./`. The [v1.37 upload format](../examples/upload/README.md) still works.

End a command with `;` to run it. Enter is off by default. Try `uname -a;`, `commands;` and `grep -h;`. The font handles these standalone requests. The example browser covers a subset of the full command index.

Download Carbon-Copy-Neon.html and open it locally in a browser with JavaScript, WebAssembly and workers enabled. The whole demo works offline. File preview apps may block scripts. No font installation is required.

## A two-minute tour

1. The first screen is a real document. In the top prompt type `cat msg;`. The file still contains NEON, although the earlier pipeline printed neon. Choose **Source** to see what was saved. No program output is stored there. Choose **Shell** to go back.
2. **New** opens the blank Qt prompts document. Try `echo night > log;echo city >> log;cat log;`. Save, quit, reopen the HTML and choose **Open** to load the downloaded text. Type `cat log;` or `fsck;`.
3. **Files & scripts** demonstrates a script saved as a file. **RISC-V programs** includes a calculator, Fibonacci and a loaded program that prints argument lengths. **Text pipelines** runs the paged table filter and offers a second field selector to try.
4. **Executable files** decodes a Base64 file, sets its execute bit and runs `./vowels Johannesburg;`. Try `./vowels AEIOU;`.
5. **Directories & PATH** lets you call `vowels hello;` by name. Use `echo $PATH;` to see the search path.
6. **8 KiB pipeline** opens the original 70-slot Qt sheet. Wait for the ready light. Check `stat big;` and `stat result;`. Try `cat big | lower | grep hello > result;` again and then `fsck;`. The matching lines occupy 3,584 bytes. Large replays can take 25 seconds or more in Firefox.
7. Use the **Commands** tab to search 65 examples. Click to insert one, edit it and type a semicolon. Some examples depend on a file from a particular sheet or a setup command. Consult the text beneath each entry.

## Editing

The semicolon is literal text. The optional Enter shortcut inserts the same character. A semicolon button is provided for touch screens. Arrow keys, Home, End, Delete and Backspace edit the current draft. Up and Down recall earlier entries. Ctrl/Command + S downloads the UTF-8 document. Ctrl/Command + O opens a saved one. Changes are not autosaved. Save at a command boundary before switching documents.

The expand icon hides the guide, and Escape closes focus mode. The plus and minus controls scale the view while preserving the tested 40 px layout and wrap width. Scroll down for older results, with the newest at the top.

**Help** explains syntax, limits and troubleshooting. **How it works** describes the renderer. The footer downloads the exact TTF and blank prompt document. Use trusted documents only. The journal contains all input in plain text.

## Boundary between editor and font

The demo embeds RISC Font v1.51 and the unchanged Proof layout.wasm. The worker shapes the document, hints glyphs and rasterises them with HarfBuzz and FreeType. The browser receives complete line bitmaps. CSS colours the image. The page does not decode terminal dots, read guest state, emulate the processor, parse commands or calculate answers.

This is a guided, append-oriented single-paragraph editor. The host protects the prompt and display markers, tracks the editable range and history using a configurable separator, estimates slots from the text, and guards input limits. It offers static examples, documents, zoom, download and open controls. These are interface conveniences beyond a stock editor. Text in completed entries is locked, as changing history can invalidate state. Dynamic command completion and direct manipulation of guest files are deliberately absent.

## Reproduce from the Git bundle

Check out the release, enter neon/ and use Python 3. Neon embeds the [layout module and runtime](../layout/README.md), the current font and [example sheets](../examples/README.md). The earlier Proof demo is available at tag `carbon-copy-proof`.

    python3 build.py
    RISC_RESULTS=$(python3 ../carbon/run_results.py neon) || exit 1
    export RISC_RESULTS
    python3 guide_test.py
    ENGINE=chromium python3 test.py write read audit demo
    ENGINE=firefox python3 test.py write read audit demo
    ENGINE=webkit python3 test.py write read audit demo
    ENGINE=chromium python3 ui_test.py
    ENGINE=firefox python3 ui_test.py
    ENGINE=webkit python3 ui_test.py
    python3 mobile_test.py
    python3 catalog_test.py
    python3 control.py
    python3 verify.py
    unset RISC_RESULTS

Tests use Playwright Python with installed browsers. Set CHROMIUM to a custom Chromium executable if needed. The control test uses DejaVu Sans on Linux. The test driver alone reads pixels back to check text. The four stages write from a blank sheet, open in a new browser process and append a note, audit in a third process and open the bundled example independently. The audit reads every byte through font commands and compares with the original input and Unix tr and grep. The included UI tests check example output, navigation, editing, shortcuts and narrow layouts. The mobile test uses WebKit with Playwright's iPhone 15 profile, not Apple hardware.

See [v1.36.3 results](RESULTS-1363.json) for the Qt and Chromium restart tests. The three-engine timings in RESULTS.txt are from v1.36.1. Timings start at keydown and include worker rendering, line updates and a layout read, excluding hardware and screen refresh. The 1,373 ordinary keys exclude 29 semicolon submissions per browser. Runs overlapped on shared Linux hardware. Results vary. Firefox reports a deprecated WASM exception instruction in the existing WASI build.

## Publishing the demo

Run `python3 neon/build.py` from the repository root and commit the generated HTML with any source changes. Run `python3 neon/architecture_test.py` to check the worked example in Chromium, WebKit and Firefox. The script uses Playwright and accepts CHROMIUM as an optional executable path.

The [Publish Neon workflow](../.github/workflows/neon-pages.yml) runs on main when the generated page, blog, documentation, Markdown, manual scripts or workflow change. It can also run manually on main. Keep Pages set to **Deploy from a branch → gh-pages → / (root)**. GitHub Actions needs contents and Pages write permission.

The workflow builds the manual from Markdown. It publishes the demo, blog and manual together, preserves other branch files and verifies all five routes under `/RISC-Font/` against Git blobs. These are the [root](https://singe.github.io/RISC-Font/), [docs/](https://singe.github.io/RISC-Font/docs/), [blog/](https://singe.github.io/RISC-Font/blog/), [blog/part-i/](https://singe.github.io/RISC-Font/blog/part-i/) and [blog/part-ii/](https://singe.github.io/RISC-Font/blog/part-ii/). The Docs link opens the published manual. See [maintainer instructions](../docs/maintenance.md) for local checks and retries.

The Blog link opens [the illustrated series](https://singe.github.io/RISC-Font/blog/) in a new tab so the current editing session stays open. Edit the standalone pages in `blog/` on main. Each article embeds its figures.
