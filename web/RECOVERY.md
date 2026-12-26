# v0.7 standalone web distribution

This is the actual separately delivered, corrected v0.7 interactive HTML.

- The released standalone HTML is preserved byte-for-byte as `demo.html`.
- `bridge.c` and `freetype-risc.wasm` are extracted from its embedded script data, not reconstructed implementations.
- The embedded font and all embedded RFX4 files match the v0.7 release bytes.
- The original standalone HTML generator was not part of this separately delivered file. The complete generator and template first appear in the recovered v0.8 archive.

The actual guest code and data remain the same; the interactive host transport changes.
