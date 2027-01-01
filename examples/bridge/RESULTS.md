# Carbon Bridge · release measurements

Copy146.ttf SHA-256 `b2afe4cbe01bd492213b989b50fef61d31082b3305686dd06256e16faaad5158`

Qt 5.15.15 used an offscreen QPlainTextEdit. Neon used the bundled editor JS and worker with Node 24, a substitute DOM, in-memory canvases and the embedded WebAssembly renderer. Chromium was unavailable. Browser and physical display latency remain unmeasured. Trials ran concurrently, alongside regression work.

Each trial includes tree, empty, full zero-filled and full nonzero workloads. Each workload starts three processes per engine for export, restore and reopening a saved sheet. Commands are entered one character at a time after setup. Ordinary key timings exclude the submitting semicolon, pastes, open and checkpoint completion. The gate is a median below 20 ms in every phase.

| Trial | Engine | Keys | Median ms | p95 ms | Max ms | ≥20 ms | Highest phase median ms |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | qt | 225 | 2.429 | 6.382 | 19.103 | 0 | 3.994 |
| 1 | node | 225 | 1.544 | 3.700 | 22.189 | 1 | 2.397 |
| 2 | qt | 225 | 2.591 | 5.178 | 19.406 | 0 | 4.090 |
| 2 | node | 225 | 1.425 | 5.660 | 16.436 | 0 | 2.426 |
| 3 | qt | 225 | 2.440 | 4.229 | 21.559 | 1 | 3.890 |
| 3 | node | 225 | 1.536 | 4.301 | 9.262 | 0 | 2.439 |

The transfer rows and subsequently saved documents matched across engines. For the nonzero disk, 32 files each held the same 2,112 bytes. An independent physical readback verified every restored file against the expected bytes. Truncating one restored file left another intact. This workload compresses well. Incompressible inputs can exceed the 47-row limit.

Both engines rejected damaged, truncated and non-empty destination cases. Overflow returned SNAP TOO LARGE and left a usable disk. The current font passed the original 100 commands (174 rows with directory listings), 44 Unix comparisons with status, 296 mixed pipelines, 137 filesystem commands and 79 utility checks.

Run [the bridge checks](README.md) for fresh results. Per-key samples, cold-open times and submissions are separate fields in the evidence archive. Run metadata identifies the base Git revision at test time. The font digest above identifies the exact tested build.
