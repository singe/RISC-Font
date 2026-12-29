# Carbon Copy Web

Open Carbon-Copy-Web.html locally in a desktop browser with JS and WebAssembly enabled. No server, font installation or package manager is required. Download the page before opening it. A file preview may block scripts or workers.

## Try it

1. Choose **Run 8 KiB example**. The button submits a batch of source commands including `cat big | lower | grep hello > result;`. The most recent command appears first. Look for OK, result 3584 19, status 0 and big 8192 43.
2. Choose **Save .txt**, close the browser completely and launch the HTML again. Choose **Open .txt** and select your download. The sheet in evidence/Pipeline.txt is also the original Qt-compatible example.
3. Type `stat result;`, then `fsck;`. Try `echo kept > note;` and `cat note;`. Save again to keep new changes. Each save downloads a new file. There is no autosave or server.
4. For a manual pipeline test, open the example and type `cat big | lower | grep hello > result;` again, followed by `stat result;`.

Each UTF-8 sheet is an append-only journal with private-use markers. Keep the markers and avoid adding newlines. Open only trusted sheets. Replaying a document executes commands on the font's virtual disk. A command takes one slot per 29 characters rounded up, up to 128 printable ASCII characters per command and 101 slots per sheet. The example uses 70. A semicolon submits, while Enter leaves the draft editable. Save only after submitting. The browser controls input, so keystrokes during submission are not accepted.

## What runs where

- The TTF is the unchanged copy/Copy1361.ttf. The build checks its SHA-256. No Chrome Type glyphs or JS command implementations are used.
- HarfBuzz 10.2.0 in WASM shapes the complete sheet, including each draft, using the TTF's own tables. No generated JS substitution rules. A native browser input displays the draft. The browser does not run the TTF through CSS.
- On commit, the UI transfers the shaped glyph IDs to a worker. It checks that previous command glyphs are an exact prefix, then loads only new glyphs on the persistent FreeType face. A fresh open creates a new worker and replays everything. The host skips idle continuations after the font reports completion and loads one copy of each repeated six-row display tile. The 40 px FreeType build and export adapter are inherited from Carbon Paper. The bridge depends on this specific WASM memory layout and the Carbon Copy display ABI.
- The CPU, commands and disk are in the TTF. JavaScript reads the hinted dot coordinates, paints the transcript on canvas, handles document I/O and generates the optional example input. The file contains no precomputed terminal screen.

## Reproduce from the Git bundle

From browser/ use Python 3 with fonttools and playwright. The compiled WASM and complete HTML are included. To optionally rebuild HarfBuzz, extract https://deb.debian.org/debian/pool/main/h/harfbuzz/harfbuzz_10.2.0.orig.tar.xz (SHA-256 620e3468faec2ea8685d32c46a58469b850ef63040b3565cde05959825b48227) and use Zig 0.14.1.

    HB=/path/to/harfbuzz-10.2.0 ZIG=/path/to/zig sh compile.sh
    python3 build.py
    CHROMIUM=/path/to/chromium python3 test.py write read audit demo

Omit CHROMIUM to use Playwright's installed Chromium. Tests refresh evidence/. Each stage launches a separate browser process with a fresh profile. The write stage types the entire fixture with Playwright keyboard events, checks pixels and compares the downloaded bytes with copy/Pipeline.txt. The read stage opens the download, checks both sizes and fsck, writes note and saves. The audit stage reopens that second download, reads note, and uses dd and cat to recover the two files from canvas pixels, using the fixture's line boundaries to unwrap text. It compares all bytes against the input and Unix tr and grep. The demo stage checks the one-click path separately.

Typing times in write.json use performance.now() in milliseconds from DOM keydown capture through the input handler and a layout read, including full-sheet HarfBuzz shaping. They exclude physical input delay, compositing, display refresh and semicolon submissions. Submission times include shaping, the worker round trip and canvas drawing commands. Open times measure sheet replay after file decoding, excluding initial page startup and file picker interaction. These tests used Linux headless Chromium 133.0.6943.0 with GPU disabled. Other environments have not been verified.
