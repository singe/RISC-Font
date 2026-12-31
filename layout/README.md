# Neon WebAssembly renderer

[Neon](../neon/README.md) embeds layout.wasm and runtime.js. The original Proof demo and its measurements are available at tag `carbon-copy-proof`.

- layout.wasm contains HarfBuzz 10.2.0, FreeType 2.13.3 and the small C layout adapter in layout.c. HarfBuzz shapes the complete UTF-16 paragraph, including positioning. The adapter wraps at glyph advances, derives line height and baseline from font metrics, and finds the caret using clusters. This is a custom minimal layout loop over standard libraries, not a Qt or Pango port.
- Each glyph cache miss calls FT_Load_Glyph with native hinting and FT_Render_Glyph in grayscale mode. Glyphs are processed in shaped order. Even zero-advance glyphs are rendered. The adapter caches the real bitmap per glyph ID on one fixed face and size. It composites alpha into line images with baseline offsets and line clipping. It never reads outline points, special glyph IDs, private memory, guest state or instruction counts.
- The renderer reuses identical leading and trailing lines across edits. A worker sends only changed RGBA rows and generic caret geometry. JavaScript displays those images with putImageData. The prompt, typed characters and all output come from WASM. A transparent textarea holds the UTF-8 document as browser text for editing. The JS controls input, opening, saving, worker lifetime, queueing, scrolling and caret display. The TTF, point size in pixels, wrap width, protected template, insertion bookmark and sample are data supplied at build time. The HTML labels and instructions describe this particular demo.
- The separate control test swaps in DejaVu Sans and an empty template, with byte-identical editor scripts. It verifies nonempty rasters, wrapping, deletion, reinsertion and a UTF-8 round trip. The ordinary font is not distributed.

## Rebuilding

Change into layout/. The checked-in layout.wasm is sufficient for `python3 ../neon/build.py`. For a clean WASM rebuild, start without an obj/ directory. Set F and HB to the extracted source roots, SYS to the WASI sysroot (/usr on Debian), and ZIG to a Zig 0.14.1 executable. Use Debian trixie clang-19, libclang-common-19-dev, lld-19, libclang-rt-19-dev-wasm32 and wasi-libc. Run `sh compile.sh` then `python3 ../neon/build.py`. The FreeType module list is ../web/modules.h. The previous WASM bridge and the previous JS shaper are not linked.

Source archives used

- https://deb.debian.org/debian/pool/main/f/freetype/freetype_2.13.3+dfsg.orig.tar.xz — SHA-256 686ec73cbf6783b245dd068a09ce807b729ac0f8a46dd70f7867923c32fdf4de
- https://deb.debian.org/debian/pool/main/h/harfbuzz/harfbuzz_10.2.0.orig.tar.xz — SHA-256 620e3468faec2ea8685d32c46a58469b850ef63040b3565cde05959825b48227
