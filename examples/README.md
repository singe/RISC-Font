# RISC Font examples

Each example includes its guide, inputs, regression scripts and recorded results. Run the commands in the guides from the repository root. The Qt and Chromium restart scripts rewrite the saved evidence, so use a disposable worktree for those runs. See the [testing guide](../docs/testing.md) for dependencies.

| Task | Guide | Sample |
|---|---|---|
| Compile C in the font | [Compiler](compiler/README.md) | [Compiler sheet](compiler/evidence/qt/Compiler.txt) |
| Install a program from text | [Upload](upload/README.md) | [Installer](upload/Paste.txt) |
| Run files and scripts | [Executables](executables/README.md) | [Word counter](executables/words.c) |
| Find a program on PATH | [Directories](paths/README.md) | [Saved shell](paths/evidence/qt.txt) |
| Pipe across directories | [Directory pipeline](directory-pipeline/README.md) | [Pipeline sheet](directory-pipeline/Pipeline.txt) |
| Open files from C | [File API](file-api/README.md) | [Relay source](file-api/relay.c) |
| Copy an 8 KiB file | [Streaming](stream-copy/README.md) | [Relay sheet](stream-copy/evidence/qt/Relay.txt) |
| Write a filter | [Pipeline stage](pipeline-stage/README.md) | [Lowercase filter](pipeline-stage/lower.c) |
| Connect two C programs | [Multiple stages](multi-stage/README.md) | [Pipeline sheet](multi-stage/evidence/qt/Pipeline.txt) |
