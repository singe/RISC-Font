# Scriptorium

Open [Scriptorium.txt](Scriptorium.txt) in Qt or select Scriptorium in Neon. Follow the [language reference and report exercise](../../docs/shell.md). Regenerate the UTF-8 sheet with `python3 examples/scriptorium/workload.py`.

Run `sh examples/scriptorium/check.sh` from the repository root. Each phase starts a new Qt process and a new Chromium process with the release HTML. Only the saved document crosses process boundaries. The test reads rendered pixels, checks reports in hex with their exit statuses, and compares the two journals byte for byte. It also tests snapshot reuse after a rewrite, invalid arguments, arithmetic bounds, cancellation and the hard step limit.

For local WASM checks without Chromium, use `NEON_ENGINE=node sh examples/scriptorium/check.sh`. Node uses the shipped worker with a substitute DOM. Its timing excludes browser painting. Ordinary typing and submission are recorded separately in each phase JSON under `results/scriptorium/`. Use the [10,000-key test](../hair-trigger/README.md) for tail latency.
