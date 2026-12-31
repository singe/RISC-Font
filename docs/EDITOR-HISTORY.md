# Reproducing the editor research

Use a clone with tags or the supplied full Git ZIP. A source snapshot without .git cannot verify its own history. Run **make history** from main. It checks the commit ID, exact file list, SHA-256, size and executable bits of each tagged tree against the two provenance manifests.

The original v1.1–v1.4 and both v1.5 ZIPs came from git archive. Their archive comments matched the recovered commits. The editor manifest comes from the archived files, excluding extra distribution patches. The fixed probe was a seven-file add-on, so its tag is a new recovery commit containing the v1.4 tree with that folder added. Its seven files were recovered directly from RISC-Font-Twilight-Probe.zip. The scratch scripts in experiments/point-cache were recovered separately and have a temporary-directory launcher. Run experiments/point-cache/run.sh from main. The two numbers per line are the top dark pixel of each glyph. Compare AB and CB before and after reversing their order.

| Tag | Original commit or recovery | Question |
|---|---|---|
| v1.1 | 7703c4f | Can a required ligature launch the Fibonacci guest? |
| v1.2 | b364351 | How far does a finite catalogue scale? |
| v1.3 | ac38610 | Who actually sees the entire argument? |
| v1.4 | 7d34e54 | Can the guest distinguish different words with identical counts? |
| v1.5-wasm | a58ddf7 | Can a shaper deliver a whole buffer? |
| v1.4-twilight-probe | 118b8a2, recovered | Can hints pass bytes between glyphs on this renderer? |
| v1.5-twilight | 8230b44 | Can the compiled guest grep variable-length arguments? |

The branches twilight, wasm-shaper and twilight-probe start from v1.4. Main merges them without rewriting the release commits. Use the matching directory README at each tag. The earlier patch references in archived READMEs refer to the original distribution ZIPs. In a clone the commits replace those patches.

    git log --graph --oneline --decorate --all
    git diff v1.3 v1.4 -- editor_font.py editor/
    git diff v1.4 v1.5-twilight -- twilight/
    git worktree add --detach ../editor-v12 v1.2

Run the Twilight and Wasm experiments in their respective worktrees with system Qt5, Python 3, fontTools, Pillow, Node and a C compiler.

    git worktree add --detach ../risc-twilight v1.5-twilight
    git worktree add --detach ../risc-shaper v1.5-wasm
    (cd ../risc-twilight && twilight/with-font /usr/bin/python3 twilight/check.py)
    (cd ../risc-twilight && python3 twilight/trace.py)
    make reference
    (cd ../risc-shaper && node shaper/test.js "$OLDPWD/reference")
    (cd ../risc-shaper && python3 shaper/native.py)

The last probe exits 77 if the optional native Wasm backend is unavailable.
