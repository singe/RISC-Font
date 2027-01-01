# Kernel and command lifetime

[Manual](README.md) · [CPU](cpu.md) · [Scheduling](scheduler.md) · [Font I/O](font-io.md)

## Where to put a breakpoint

The useful boundaries are the reader, guest entry, dispatch, a stop and publication. Python builds the instructions for the font. A debugger attached to the builder sees code generation. To observe a running command, trace the generated machine or instrument its storage cells.

1. In [font/build.py](../font/build.py), the reader (TrueType function 51) reconstructs input, initialises volatile state and selects a session checkpoint. Some operations end on the font side. Guide lookup (192), upload processing (194), the [disk hook](../kernel/disk.py), pipeline detection (229), standalone loading (199) and path translation (219) can answer or transform a request.
2. [startup.S](../kernel/startup.S) sets sp to 0x5000, calls the guest shell and ends at EBREAK. In [shell.c](../kernel/shell.c), follow `shell` through state recovery, `pending_control` and `transcript`. A pending job restricts dispatch. Otherwise the parser builds a stage or pipeline plan.
3. Guest calls use ordinary RV32I calls. Device loads and stores take the interpreter through the [memory handlers](../cpu/execute.py). For example, a character written to 0x5c00 goes to the UART buffer. Output only becomes visible when the display glyphs render.
4. The guest signals SESSION_COMMIT. Values 2, 1 and 3 distinguish an active job, a retained job snapshot and the no-job case. A nonzero commit and normal stop allow finalisation. Disk, path, upload and loader handlers reconcile their state, then the display and completed command ordinal can advance. An ordinary application error can still complete a command.

## Which firmware is running?

[kernel/firmware.py](../kernel/firmware.py) checks the base ROM digest and constructs a resident extension at 0x7800–0xbfff. It redirects precise addresses in the old program. A source-only reading of the historic eight-file shell misses the effective implementation.

| Base location | Look for | Change here |
|---|---|---|
| 0x630, 0x634 | Extended file lookup | [file_find.S](../kernel/file_find.S) |
| 0x196c, 0x19cc, 0x1a10 | Seek, read and write extensions | [firmware patches](../kernel/firmware.py) |
| 0x1fa4, 0x205c | Single job and probing | [jobs.S](../kernel/jobs.S) |
| 0x20dc, 0x2110 | Pipeline plan and stage dispatch | [resident linker](../kernel/firmware.py) |

These are build-specific PCs. Relinking a function can shift every later patch. Preserve the hash check and rederive offsets after any base ROM change.

## When a glyph runs out of time

The outer loop in `schedule` (149) executes blocks of 128 guest steps, with early checks and tighter limits for device-heavy and paged work. This is a work counter. Wall time varies by renderer. The command has one launch and 175 continuation opportunities. Dynamic code shares a separate 262,144-instruction budget.

| Stop reason in storage 66 | Action |
|---|---|
| 1 | Check for a recognised firmware gate, otherwise handle completion |
| 2 | Trap, inspect PC and the selected instruction or memory region |
| 3 | Dynamic instruction allowance exhausted |
| 4 + slot | Arrange a utility page fill and retry the fetch |

After seven blocks the dispatcher checks for page work. Active utility pages and loaded programs use at most 14 blocks, resident work up to 20. Storage 65529 counts disk traffic. The first guard checks for a count below 320 and later guards tighten as the slice ends.

A slice can also end without a guest stop. The builder's `context` saves storage 0–127, the working RAM starting at 0x44c0, UART, input and the active overlay in twilight points beginning at 32432. `checkpoint` handles persistent session data separately. PENDING at 38144 records the slot and continuation number with input metadata. `resume` (150) checks sequence, restores state, handles outstanding pages and re-enters the loop. A stale continuation must never run against a different command. Look at `bad` for the visible failure marker.

This snapshot serves the renderer. It is independent of shell `resume;`, and closing the editor discards it. [Saving a document](getting-started.md) preserves the inputs for replay.

## Input wait

[The firmware overlay](../kernel/firmware.py) changes the ordinary API syscall pointer at 0x249c. A stop whose next PC is terminal_resume is an input wait when the terminal is armed. It bypasses normal exit and reuses the existing CPU frame. The terminal state, queue and submission heading occupy the gap between the executable banks and the stage workspaces. The pending glyph field is cleared so a subsequent journal entry can supply input. The saved launch arguments remain separate from the typed reply. See [foreground scheduling](scheduler.md).
