# Third-party components

- **mini-rv32ima**, by Charles Lohr — the original upstream header is retained
  with its [MIT license](../LICENSE-mini-rv32ima). The native emulator is a
  separate test oracle only. <https://github.com/cnlohr/mini-rv32ima>
- **FreeType 2.13.3** — the checked-in browser WASM is built from unmodified
  FreeType sources with a thin project bridge. The generated standalone
  terminal includes FreeType, WASI libc and LLVM runtime license notices.
  See the page's license disclosure and `web/build_freetype_wasm.sh`.
  <https://freetype.org/>
- **Shellvetica** and **TTF-DOOM** — inspirations/prior art, credited in
  the original project release; no font data from those projects was reused.
  <https://eieio.games/shellvetica/> and
  <https://github.com/4RH1T3CT0R7/ttf-doom>.

No new license is granted for original project code by this repository
reconstruction. The repository owner should select the appropriate license
before public distribution; retain applicable third-party notices.
