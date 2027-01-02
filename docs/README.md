# RISC Font system manual

RISC Font runs a small computer while a text renderer draws a document. The editor stores what you type. The font turns completed commands into input, executes a RISC-V guest, manages a disk and draws the result. Saving the document gives you a way to reproduce that disk in a fresh process.

This manual covers **v1.51 *Scriptorium***. [Write and run a saved report](shell.md) with arguments, conditions and a record loop. [Edit, compile and run a lowercase filter](compiler.md) on an 8 KiB guest file. See [user space and utility dispatch](userspace.md) for the differences between builtins, ROM entries and disk programs. Use the matching font when reopening a saved sheet. A command journal can produce different results under a different firmware version.

## Choose a starting point

| I want to… | Start here | Then read |
|---|---|---|
| Run the OS and keep my work | [First session](getting-started.md) | [Shell and scripts](shell.md), [command reference](commands.md) |
| Edit a file and recover a failed save | [Fine Editor](shell.md) | [First exercise](getting-started.md) |
| Answer a running C program | [Foreground input](shell.md) | [Read semantics](syscalls.md) |
| Recycle a full sheet | [Groundhog Day](bridge.md) | [Restart tests](testing.md) |
| Transfer a disk without its history | [Carbon Bridge](bridge.md) | [Disk layout](filesystem.md) |
| Build a C program | [Programming guide](programming.md) | [Application ABI and RFX4](abi.md), [system calls](syscalls.md) |
| Compile at the prompt | [Kindling compiler](compiler.md) | [Pipes and scheduling](scheduler.md) |
| Follow one command through the machine | [System architecture](architecture.md) | [Font I/O](font-io.md), [kernel](kernel.md) |
| Change the processor or memory system | [CPU and address spaces](cpu.md) | [Paging](paging.md), [filesystem](filesystem.md) |
| Fix a failure or ship a change | [Limits and diagnostics](limits.md) | [Maintainer guide](maintenance.md), [testing](testing.md) |

## Follow a pipeline

For a register-by-register file read, see [the syscall walkthrough](syscalls.md). For a complete workload, start with `cat /data/big | ./lower | ./grep hello > /tmp/result;` in the **Two C stages** sheet. Ask three questions.

1. Why does typing the last letter do very little, while typing the semicolon runs the machine? See [how the renderer encodes a command](font-io.md).
2. How can two programs linked at the same address take turns? See [the scheduler](scheduler.md) and [executable banks](paging.md).
3. Where did the 3,584 bytes go if the file I saved is only a few kilobytes? See [disk allocation](filesystem.md) and [cold replay](getting-started.md).

## Release material

The manual describes the working tree. The [original v2 roadmap](ROADMAP-v2.md) is historical. Sheet recycling remains open. [Original history](HISTORY.md), [editor history](EDITOR-HISTORY.md), [v1.0 repository guide](REPOSITORY.md), [third-party notices](THIRD_PARTY.md) and the [research articles](../blog/) provide background. The [project repository](https://github.com/singe/RISC-Font) is the upstream home. Local branches and published Pages can differ.
