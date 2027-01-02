# RISC Font examples

[Carbon Bridge](bridge/README.md) includes a [restored disk](bridge/fixtures/Bridge.txt) and restart tests.

Each example includes its guide, inputs, regression scripts and recorded results. Run the commands in the guides from the repository root. The restart launchers keep each new Qt and Chromium run under `results/` and print its location. See the [testing guide](../docs/testing.md) for dependencies.

| Task | Guide | Sample |
|---|---|---|
| Measure 10,000 ordinary keys | [Hair Trigger](hair-trigger/README.md) | [Busy sheet](hair-trigger/Typing.txt) |
| Compile C in the font | [Compiler](compiler/README.md) | [Compiler sheet](compiler/fixtures/Compiler.txt) |
| Install a program from text | [Upload](upload/README.md) | [Installer](upload/Paste.txt) |
| Run files and scripts | [Executables](executables/README.md) | [Word counter](executables/words.c) |
| Find a program on PATH | [Directories](paths/README.md) | [Saved shell](paths/evidence/qt.txt) |
| Pipe across directories | [Directory pipeline](directory-pipeline/README.md) | [Pipeline sheet](directory-pipeline/Pipeline.txt) |
| Open files from C | [File API](file-api/README.md) | [Relay source](file-api/relay.c) |
| Copy an 8 KiB file | [Streaming](stream-copy/README.md) | [Relay sheet](stream-copy/fixtures/Relay.txt) |
| Write a filter | [Pipeline stage](pipeline-stage/README.md) | [Lowercase filter](pipeline-stage/lower.c) |
| Connect two C programs | [Multiple stages](multi-stage/README.md) | [Pipeline sheet](multi-stage/fixtures/Pipeline.txt) |
