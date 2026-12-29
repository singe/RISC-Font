# RISC-Font v1.36.2 · Chrome Type

Type `fsck;` in an empty Chromium textarea. The locally installed TrueType font draws the command and the filesystem check result. Copying the contents still gives you the five characters `fsck;`. There is no script, WebAssembly, canvas, extension, remote font or hidden input in the demo. Its content security policy blocks script execution.

## Try it on Linux

Extract the ZIP. From that directory, install the font and its family-specific Fontconfig preferences for your user.

```sh
mkdir -p "$HOME/.local/share/fonts" "$HOME/.config/fontconfig/conf.d"
cp ChromeType1362.ttf "$HOME/.local/share/fonts/"
cp 99-chrome-type.conf "$HOME/.config/fontconfig/conf.d/"
fc-cache -f "$HOME/.local/share/fonts"
fc-match 'RISC Font Chrome Type'
```

Check that fc-match reports ChromeType1362.ttf. Close all Chromium processes, reopen Chromium with JavaScript disabled and open Chrome-Type.html locally. Use 100% zoom and a display scale of 1× for the tested 40-pixel rendering. Type `fsck;` in the field, with no dollar sign or Enter. Expect a prompt with the command and a second row reading OK. To try another command select the field's entire contents and replace them.

The tests used Linux x86-64 headless Chromium at 1×. Desktop XFCE, Alpine Chromium, other operating systems, other display scales and other browsers have not been verified. A literal command or empty drawing can indicate a fallback font or a rendering path that ignores native hinting. Check local font selection and restart the browser. Keep full native hinting enabled for this family.

## Scope

This browser milestone accepts one command on an empty disk. The input vocabulary is finite. Supported spellings are `fsck;`, `df;`, `ls;`, `true;`, `false;`, `status;`, `fsck x;`, `stat a;` and `echo hi;`. The last three exercise argument handling. Unsupported input is outside the demo's contract. The release has no interactive multi-command session, persistent disk, shell pipelines or general input parser for Chromium. The earlier Carbon Copy target remains available for Qt. The earlier 20 ms typing target was not benchmarked here.

## How it works

The font uses required OpenType ligatures to group each supported prefix as typing proceeds. The first letter is marked only at the start of a run. This also prevents the letters ls inside false from starting a second command. A semicolon finishes the cluster. The final composite glyph contains the encoded input bytes, the original reader call and a drawing program. It does not contain an outline of the answer.

The build copies Carbon Copy's fpgm and prep tables byte for byte and checks them after serialisation. Function 51 takes the input through the existing guest launch path. The filesystem routine in carbon/disk.py runs inside the TrueType interpreter on the guest commit path. It checks the directory, allocation counts, block ranges, uniqueness and free list. The glyph reads the journal and paints up to three rows of 24 cells. A collinear component preserves the original reader's 32,128-point budget.

## Tests

The evidence directory contains screenshots and JSON results from Chromium 133.0.6943.0 and 156.0.8078.159. The test driver sends keyboard input through Playwright with page JavaScript disabled. It verifies the underlying textarea value, reads the visible characters from screenshot pixels and checks that the page requests only its HTML file.

| Test | Expected visible output |
|---|---|
| Release font, empty disk | OK |
| Test build with a one-byte file occupying one block | OK |
| Same test with that file pointing into the free list | BAD FS |
| Release font with an extra argument, fsck x | ERR |

The occupied and overlap fixtures are separate test builds generated in a temporary directory. They differ in one block reference. The release font starts with an empty disk. The tests also check incomplete input, a misleading prefix, individual keystrokes and inserting the entire command at once.

## Rebuild

Use a full Git clone. The release was built with fontTools 4.61.1. Python requires fontTools, Pillow and Playwright for the combined build and test workflow. Supply a local Chromium executable. The test uses a temporary Fontconfig directory and regenerates the evidence for that browser version.

```sh
cd chrome
python3 build.py
sha256sum -c SHA256SUMS
python3 test_chromium.py /path/to/chromium-headless-shell
```
