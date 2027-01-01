# Limits and diagnostics

[Manual](README.md) · [First session](getting-started.md) · [Testing](testing.md)

## Which resource ran out?

| Resource | Bound | Reason and next step |
|---|---|---|
| [Checkpoint](bridge.md) | 47 rows of 7 words | Includes metadata and compression tokens. Keep the journal if the image overflows. |
| [Journal](font-io.md) | 101 ordinary slots of 29 characters plus one for [roll](bridge.md) | Shaping uses a fixed set of indexed input glyphs. Start a fresh sheet for a large install. |
| [Command](shell.md) | 128 characters | Guest input buffer. Split encoded payloads across commands. |
| [Display](font-io.md) | 32 columns, 48 UART rows per response, 176 document rows | Fixed output slots and tile geometry. Redirect and inspect ranges. |
| [Disk](filesystem.md) | 32 records, 352 blocks of 192 bytes | Names and data use different pools. Check both ls and df. |
| [File](filesystem.md) | 8,192 bytes, 43 direct blocks | The streaming window spans one file. Use multiple files for larger data. |
| [Inline processing](filesystem.md) | 1,524 bytes | A 1,536-byte guest record includes its header. Use descriptors or a streaming path. |
| [Paths](filesystem.md) | 7 bytes per name, 128 per path, PATH 64 | Fixed metadata and port buffers. Use cd or shorter names. |
| [Applications](abi.md) | 1,024 bytes including constants, 3 named banks | One fixed overlay. Trim constants or use a paged utility. |
| [Pipelines](scheduler.md) | 3 tasks, 2 pipes, 256 stack bytes per task | Fixed frames and endpoints. Use a temporary file between longer chains. |
| [Stage memory](syscalls.md) | 2,048 private bytes per uploaded stage | Use chunks and preserve only a partial record. Resident C reserves 256 of these bytes for arguments. |
| [Descriptors](syscalls.md) | 4 open files plus standard streams | One shared table. Close early. |
| [CPU](kernel.md) | 176 glyphs, 262,144 dynamic instructions | Bounded continuation and overlay work. Batch I/O and test the worst-case input. |
| [Utility pages](paging.md) | 5,120 bytes per virtual image, 800 per page | Fixed fetch stride and decoded frame. Inspect the generated boundaries. |

A maximum in one row does not promise success at all other maxima. For example, a legal 8 KiB input with no newline exceeds the sample grep's line capacity. A file of many short lines may fit that filter yet exceed the CPU allowance.

## Triage by symptom

| Observation | First check |
|---|---|
| Boxes or plain punctuation | Verify the face, private markers, shaping and native bytecode hinting. Use the matching Neon file as a control. |
| Draft visible, no output | Type the final semicolon, check remaining slots and verify the caret is before the stop marker. |
| Old or duplicated output | Reopen a saved copy in a fresh process with one font version. Compare the UTF-8 paragraph before changing firmware. |
| JOB BUSY | Resume the pending batch or cancel it. |
| Command runs the wrong implementation | Compare programs, ls -l and PATH. Use an explicit path for a disk executable. |
| UPLOAD ERROR | Start a fresh transfer. Check whole hex pairs, checksum and remaining journal slots. |
| Empty or short result | Inspect status immediately, then stat, df and fsck. Check line length, collection limits and output expansion. |
| Wrong code after a yield | Check the selector, text length and decode invalidation before changing the context frame. |
| BAD FS | Preserve the sheet. Bisect complete commands using a fresh face each time. fsck only audits. |
| Renderer error or process crash | Record exact font hash, renderer versions, scale, sheet and shortest reproducer. Stop using the failing renderer for that sheet. |

Report failures with the actual document when safe, expected rows, observed pixels and whether the failure requires a cold open. Deleting a guest file leaves its original commands in the journal.
