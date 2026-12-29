# Proof — a single-paragraph WASM typesetter

Open Proof.html locally with JavaScript, WebAssembly and workers enabled. The file includes the original Carbon Copy font, its two example documents and a single compiled module. No network service, browser extension or local font installation is required.

## Try the disk

1. Choose **Open 8 KiB example**. This opens the original Qt Pipeline.txt and renders it from scratch. The latest command is at the top. Wait for “Rendered” and look for OK, result 3584 19 and status 0.
2. Type `cat big | lower | grep hello > result;` at the prompt. Then type `stat result;` and `fsck;`. Each semicolon is an ordinary typed character that the font recognises. The page has no submit button or submit-key handler.
3. Try `echo kept > note;` then **Save .txt**. Close the browser completely. Open the HTML again, select **Open .txt**, choose the downloaded document and type `cat note;`. The output should include kept.
4. **New** opens Prompts.txt. Save only at a command boundary. A draft may hide history until the next submission. Opening a document runs its contents inside the font. Use trusted files and keep all private-use markers.

The font allows up to 101 slots. Each command takes at least one, with a new slot for each 29 characters. A command can contain up to 128 printable ASCII characters. The supplied example has 70 occupied slots. The generic editor does not enforce these font limits or interpret shell errors. Backspace recreates the face, so correcting a draft in a long document can take as long as reopening it. This is a one-paragraph, append-oriented editor, with a fixed insertion bookmark before a protected suffix. It has no general navigation, undo, bidi layout or multiline input.

## What changed

The previous browser host understood the shape of the guest's command stream. It identified groups of 175 continuations, read private coordinates to skip work, selected tiles and reconstructed dot patterns. Proof removes that logic entirely.

- layout.wasm contains HarfBuzz 10.2.0, FreeType 2.13.3 and the small C layout adapter in layout.c. HarfBuzz shapes the complete UTF-16 paragraph, including positioning. The adapter wraps at glyph advances, derives line height and baseline from font metrics, and finds the caret using clusters. This is a custom minimal layout loop over standard libraries, not a Qt or Pango port.
- Each glyph cache miss calls FT_Load_Glyph with native hinting and FT_Render_Glyph in grayscale mode. Glyphs are processed in shaped order. Even zero-advance glyphs are rendered. The adapter caches the real bitmap per glyph ID on one fixed face and size. It composites alpha into line images with baseline offsets and line clipping. It never reads outline points, special glyph IDs, private memory, guest state or instruction counts.
- The renderer reuses identical leading and trailing lines across edits. A worker sends only changed RGBA rows and generic caret geometry. JavaScript displays those images with putImageData. The prompt, typed characters and all output come from WASM. A transparent textarea holds the UTF-8 document as browser text for editing. The JS controls input, opening, saving, worker lifetime, queueing, scrolling and caret display. The TTF, point size in pixels, wrap width, protected template, insertion bookmark and sample are data supplied at build time. The HTML labels and instructions describe this particular demo.
- The separate control test swaps in DejaVu Sans and an empty template, with byte-identical editor scripts. It verifies nonempty rasters, wrapping, deletion, reinsertion and a UTF-8 round trip. The ordinary font is not distributed.

## Rebuilding from the Git bundle

Clone the bundle and change into layout/. The checked-in layout.wasm is sufficient for `python3 build.py`. The builder verifies the SHA-256 of ../copy/Copy1361.ttf and does not rebuild or modify it. For a clean WASM rebuild, start without an obj/ directory. Set F and HB to the extracted source roots, SYS to the WASI sysroot (/usr on Debian), and ZIG to a Zig 0.14.1 executable. Use Debian trixie clang-19, libclang-common-19-dev, lld-19, libclang-rt-19-dev-wasm32 and wasi-libc. Run `sh compile.sh` then `python3 build.py`. The FreeType module list is ../web/modules.h. The previous WASM bridge and the previous JS shaper are not linked.

Source archives used

- https://deb.debian.org/debian/pool/main/f/freetype/freetype_2.13.3+dfsg.orig.tar.xz — SHA-256 686ec73cbf6783b245dd068a09ce807b729ac0f8a46dd70f7867923c32fdf4de
- https://deb.debian.org/debian/pool/main/h/harfbuzz/harfbuzz_10.2.0.orig.tar.xz — SHA-256 620e3468faec2ea8685d32c46a58469b850ef63040b3565cde05959825b48227

## Reproducing the tests

Use Python with Playwright and the three browser binaries installed. Set CHROMIUM to an executable to override Playwright's default Chromium. The Chromium run used @sparticuz/chromium 133.0.0. Run these from layout/ in the repository.

    ENGINE=chromium python3 test.py write read audit demo
    ENGINE=firefox python3 test.py write read audit demo
    ENGINE=webkit python3 test.py write read audit demo
    python3 control.py /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf

Each stage starts a separate Linux headless browser process with a new profile. The test harness alone knows the commands, cell geometry and expected answers. The write stage types all 29 commands beginning with a blank sheet, checks canvas pixels and compares the downloaded bytes to the original Qt document. Read opens that download, checks both sizes and fsck again, writes a note and saves. Audit reopens the second download, reads the note, then reads back both files via dd and cat. It unwraps canvas pixel rows using the fixture line lengths, compares all input bytes and compares all output bytes with C-locale tr and grep. Demo checks the bundled example separately.

The raw key values and command times in evidence are milliseconds. Each key is paced until the preceding render finishes. Timing starts at DOM keydown and ends after shaping, glyph lookup, rasterisation on cache misses, worker transfer, canvas writes and a forced layout read. Screen refresh and physical input latency are excluded. Semicolons are separately timed command submissions. Reopen measures fresh worker startup and rendering after file decoding. Runs overlapped on a shared Linux host. These are observations, not latency guarantees. Firefox logged a deprecation warning for the WASM legacy exception instruction used by the WASI build. WebKit on Linux does not verify Apple Safari.

Run `python3 verify.py` after the tests to check the embedded assets, compare the three saved documents and output hashes, and report timing statistics. The included test harness used Playwright 1.62.0. RESULTS.txt contains the recorded figures.
