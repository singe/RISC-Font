# System architecture

[Manual](README.md) · [Font I/O](font-io.md) · [CPU](cpu.md) · [Kernel](kernel.md)

RISC Font has two instruction sets. FreeType executes TrueType instructions in a glyph program. Some of those instructions implement a RISC-V processor. That processor executes another instruction stream, including a shell compiled from C, handwritten resident routines and programs supplied by the user. A program can change guest state without ever changing the editor's text buffer.

![From editable text through shaping and hinting to the guest and visible output](figures/machine.svg)

## What lives where?

| Layer | Responsibility | Entry point |
|---|---|---|
| Editor | Text, selection, cursor, saving and reopening | [Qt viewer](../copy/editor.py), [Neon editor](../neon/editor.js) |
| Shaper | Map characters to glyphs, substitute sequences, position output tiles | [GSUB and GPOS generation](../font/build.py), [web layout](../layout/layout.c) |
| TrueType machine | Run glyph functions, store checkpoints, implement the CPU and devices, serve selected commands | [VM builder](../font/build_font.py), [editor font builder](../font/build.py) |
| Guest firmware | Boot, parse, dispatch, schedule, call applications and manage descriptors | [startup](../kernel/startup.S), [shell](../kernel/shell.c), [firmware linker](../kernel/firmware.py) |
| Applications | Consume arguments, bytes and guest services | [ROM programs](../userland/apps/), [resident tasks](../userland/tasks/), [disk stages](../examples/multi-stage/) |

The term **kernel** in this manual means the control and resource-management code spread across the guest firmware and TrueType device handlers. There is no privilege switch, host process per task or hardware-enforced user/kernel address separation. The application ABI is a programming contract. The guest has no system call that invokes a host shell.

## Walk through one command

Open the [Tandem example](../examples/multi-stage/fixtures/Pipeline.txt). Its journal creates directories, builds a mixed-case 8 KiB file and installs two RFX4 binaries. Run

```text
cat /data/big | ./lower | ./grep hello > /tmp/result;
```

1. **Commit input.** The terminator makes the shaper emit writer glyphs. The reader reconstructs 52 command bytes from two input slots. The font marks a shell command with `$` and a foreground reply with `>`. Neither prompt is stored in the document.
2. **Bind names.** The path layer resolves /data/big and the target directory. The loader checks execute permission and image headers for both paths containing a slash in command position. Each gets a slot-specific code bank. The line photographed in the transcript retains the original spelling.
3. **Build tasks.** The resident dispatcher gives cat a file reader and pipe A writer. The lowercase program receives pipe A and pipe B. The literal filter gets pipe B and a file writer.
4. **Move data.** The first mixed-case match starts at byte 62 of the demo fixture. It crosses a 64-byte boundary. A filter that restarted its search on every read could lose it. The [actual grep](../examples/multi-stage/grep.c) preserves unfinished lines in its workspace.
5. **Resume computation.** A full pipe switches tasks. A spent glyph budget suspends the whole processor. These are independent events. On a task switch the return PC is only meaningful with the correct program mapped.
6. **Finish.** The last stage supplies status zero. The result is 3,584 bytes, requiring 19 disk blocks. `stat /tmp/result;` displays `result 3584 19`. Saving preserves the commands that reproduce the result.

## How the live prompt works

The font records the owner of a submission before dispatch. When execution pauses or ends, it publishes the next owner alongside the transcript. A small hinted glyph reads that flag after the final execution glyph and before any draft text. Each journal slot has its own prompt glyph so a renderer can cache it during typing. A fresh process reconstructs the prompt by replaying the same sheet. Neither editor decides which symbol to draw.

## Three kinds of state

| Lifetime | Example | Where it survives |
|---|---|---|
| Within an instruction slice | Decode pointers, scratch counters | TrueType storage cells |
| Across glyphs in a live renderer | CPU frame, pipe contents, block maps, display ring | Explicitly saved state in twilight point coordinates, restored as needed |
| Across editor processes | Commands, encoded input and markers | UTF-8 document |

The operating system is driven by rendering. An idle terminal has no clock interrupt executing in the background. A new face has to replay the document. This explains why a simple edit, a submission and a cold open have very different timing profiles.
