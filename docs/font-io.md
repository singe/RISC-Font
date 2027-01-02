# Font I/O and the document protocol

[Manual](README.md) · [Architecture](architecture.md) · [Kernel execution](kernel.md)

## Why two font mechanisms are needed

OpenType glyph substitution (GSUB) can see a sequence of glyphs and their neighbours. TrueType hinting can compute, branch and move points, but a glyph program normally sees one outline at a time. GSUB cannot read the result of a subsequent hint program. The bridge is an **ordered sequence of glyph identities**. On input, execution order encodes bytes. On output, GSUB reserves display positions in advance and later hint programs draw into them.

## Document grammar

[font/layout.py](../font/layout.py) defines the framing constants and [font/build.py](../font/build.py) writes the blank documents. The ordinary sheet is one UTF-8 paragraph.

| Element | Representation | Use |
|---|---|---|
| Prefix | U+E000 | Start of the ordinary editable sheet |
| Body | Printable ASCII commands with U+003B terminators, then optional draft | Only region the user edits |
| Stop | U+E001 | End of input, before the display |
| Row markers | 176 consecutive characters U+E002 through U+E0B1 | Reserved output positions |

The alternate U+E100 prefix is used by import tooling. Use [Prompts.txt](../copy/Prompts.txt) as the template. A completed document ends its **body** in a semicolon. The final character of the document is a display marker. Do not strip the suffix or append a newline.

## From a character to a byte

1. The required-ligature feature in the font splits completed input at 29-character boundaries. Long commands have intermediate readers. Only the last launches a command.
2. [codec128.py](../font/codec128.py) builds a codebook from permutations of five distinct digits. It packs an order in base eight and folds it with `(n + n // 128) % 256`. The first order for each distinct folded value supplies printable ASCII other than semicolon. This fold indexes a decoding table. It is not itself the ASCII byte.
3. The substitutions expand each character to five writers, then assign the writer identities for the column and slot. A renderer can cache by glyph ID. Reusing the same writer for repeated letters would therefore lose side effects. Distinct positions and ordinals give the renderer fresh work.
4. In `writer`, the font shifts a five-digit register and tracks the slot and count. A complete repeated sequence resynchronises the register. In `launch` the reader checks the observations, reconstructs chunks, and gathers the final command into guest input RAM. The final chunk length has its own encoded writers.
5. The committed ordinal and pending marker gate execution. Repainting a completed command must not append data or launch the guest a second time.

The command budget counts **chunks**, not bytes on disk. A 29-character command uses one. A 30-character command uses two. The 128-character input buffer limit still applies even if many slots remain.

## Why drafts stay fast

On a draft, a reverse contextual lookup follows prior terminators, marks archived bodies for deletion from the shaped glyph buffer and retains an ordinal for screen selection. The document itself remains intact. The draft retains visible advances. On submission the shaper again exposes completed command sequences, allowing an empty face to replay everything. Reopening mid-draft can defer replay until the next submission.

### Hair Trigger lookup order

The [font builder](../font/build.py) removes archived text from the glyph buffer before numbering the remaining separators. A reverse lookup marks completed bytes by working back from their terminators. This leaves the draft alone. Successive lookups test one bit of the draft length at a time to choose the padding glyph.

For submitted text, temporary tags mark chunk boundaries. The font assigns each byte a column before expanding it into five ordered writers. A group lookup narrows the slot search to at most twelve candidates. Temporary tags disappear before rendering. The same grouping principle selects screen rows while preserving individual marker clusters. The 29-character chunks, 101 ordinary slots, reserved rollover slot and 248 execution slices remain unchanged.

## From guest output to pixels

Character output goes to the guest UART at 0x5c00. Its 1,536 cells correspond to 48 rows of 32 characters. A newline advances to the next row. On commit, `occupied` finds the last used row, preserving internal blank lines. `publish` packs two bytes into each point in a 256-row ring. The heading and output are placed so the newest command appears at the top.

The display uses four eight-character tiles per row, grouped in six-row bands. Glyph positioning (GPOS) aligns repeated tile references across wrapped lines so clipping a line need not erase the band. `draw_row` reads the ring and projects bitmap dots onto outline points. It never reruns the shell. Output is pixels. Copying the underlying document copies its journal.

## Disk transfer

[Carbon Bridge](bridge.md) uses printable rows already supported by this grammar. The image can initialise the disk before the first CPU launch. The session magic in the saved CPU header now determines whether to resume the guest. A visible transcript can exist before that header does.

## Renderer contract

[layout.c](../layout/layout.c) creates a HarfBuzz font from the font blob, shapes text and rasterises glyphs with FreeType. `glyph` uses native hints with auto-hinting and bitmap strikes disabled, then caches the grayscale result by glyph ID. [Neon](../neon/editor.js) manages editing, markers, examples, a worker, changed rows and the caret. The browser's normal textarea renderer does not execute the demo. A local font in an arbitrary native text field has no equivalent guarantee.

The [Qt viewer](../copy/editor.py) instead uses the widget's text stack. Its saved text is the same interchange format. Keep one face, size and sheet together. Test a cold open and a warm repaint whenever changing lookup order, font names, glyph count or tile geometry. [The pixel tests](testing.md) catch failures invisible to a table validator.

The [journal layout](../font/layout.py) defines the command width, ordinary budget, total slots, line limit and checkpoint versions. Both the font and Neon build consume it. The extra slot accepts only [roll](bridge.md). A fresh sheet starts with the validated transfer prefix and discards previous command history.
