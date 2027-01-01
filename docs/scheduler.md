# Cooperative task scheduling

[Manual](README.md) · [Kernel](kernel.md) · [Memory banks](paging.md) · [Writing stages](programming.md)

A pipeline runs inside one guest on one emulated CPU. A task keeps its own call stack, so C code can block inside a read and continue at the same call site. With three stages, two small pipes carry an 8 KiB file in many passes.

![Task transitions at the stream interface](figures/tasks.svg)

## Construct the job

In [jobs.S](../kernel/jobs.S), follow `jobsingle`, `probe` and `resolve`. The planner chooses eligible commands and binds a source, zero to two pipe connections and a sink. Legacy command forms can follow the original shell path. [aout.py](../kernel/aout.py) validates the disk stages before opening the destination. This protects an existing result against an invalid later image. A failure during execution can still leave changes.

Each slot gets 256 stack bytes in the area beginning at 0x47c0. A synthetic frame returns into `startjob`. Registers s0 through s4 supply entry, read, write, argument and workspace. Resident C tasks receive the [stage interface](../userland/tasks/stage.h). Uploaded programs enter [disk_stage](../kernel/stage.S), which publishes callbacks and workspace, then calls the ordinary application entry.

## One pass through the queue

[kernel/scheduler.S](../kernel/scheduler.S) holds the queue at 0x4a80. The current and end fields use **byte offsets**. Three tasks use 0, 4, 8 and an exclusive end of 12. State words start eight bytes into the queue.

1. In the example, cat fills A. The next write needing space saves its progress and marks cat waiting for space (1).
2. `schedule` wakes the downstream reader only if it was waiting for data (3). It scans from the next slot, wraps and chooses the first ready (0) task. A retired task (2) stays retired.
3. Lower reads a chunk and fills B. Grep can consume B even if cat is still asleep. A reader that runs out of data wakes a blocked writer on that same connection. Reaching the end of a buffer alone does not imply EOF.
4. On producer return, `startjob` closes its outgoing pipe and retires the slot. The reader drains remaining data before observing zero. The last task returns to the saved caller and supplies the pipeline status. An uploaded stage that returns early goes through `drain_stage` first so its producer can finish.

## Buffers and switches

A at 0x4640 holds 64 bytes for a pair and 128 for a triple. B at 0x4a00 holds 64. Each record uses offsets +20 produced, +24 consumed, +28 closed, +36 and +40 full/empty events, +44 cumulative offered bytes and +64 data. Inspect the live cursors for occupancy. The cumulative count can keep rising as the same storage is reused. A partial read is normal. A blocked write can span many switches.

`switch` allocates a 64-byte frame, saves ra and s0–s11, stores sp through the outgoing control pointer, loads the incoming sp, selects the [incoming bank](paging.md) and restores its frame. Caller-saved registers follow the standard call convention. The extra port write is generated during the editor build. Reading the assembly alone misses it.

## Progress rules

A compute loop with no I/O can monopolise the guest until its execution allowance expires. Glyph suspension preserves that same runnable task. There is no timer-driven fair scheduling. For a hang, inspect the closed bits, both cursors and the waiting direction of each neighbour. For wrong output after a switch, inspect the bank selector before inspecting the C filter.

## Foreground suspension

The yellow state in the diagram belongs to the standalone application. It occupies no pipeline queue slot. [terminal_call](../kernel/foreground.S) reads a device status byte. Zero delegates to the original firmware, one means wait, two means EOF, and higher values encode available bytes plus two. A second port consumes one queued byte. When the queue is empty the guest executes a single EBREAK. The PC now points to terminal_resume.

[The font](../kernel/foreground.py) saves the CPU continuation and advances the journal ordinal after publishing INPUT. A repaint never schedules the reader. A later answer restores the frame, clears the previous display output and resumes at the instruction following EBREAK. Surplus bytes stay queued for a short read. EOF remains latched until exit. Cancellation finalises pending file bookkeeping, releases the transient executable and returns to the shell. Standard glyph yields still continue within a submission.
