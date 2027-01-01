# CPU and address spaces

[Manual](README.md) · [Kernel](kernel.md) · [Paging](paging.md) · [ABI](abi.md)

## Two levels of execution

[ttasm.py](../font/ttasm.py) emits TrueType stack instructions. The TrueType font program (`fpgm`) defines callable routines. The control value program (`prep`) initialises data for the current size. Glyph programs call those routines. `WS` and `RS` access indexed storage. `SCFS` and coordinate reads let the machine use points in the twilight zone, a TrueType point array independent of the visible outline. The emitter compensates for 26.6 scaling in multiplication and division.

[isa.py](../cpu/isa.py) defines the instruction records. [execute.py](../cpu/execute.py) emits the guest CPU. Each RISC-V integer register is two 16-bit limbs in storage. The low halves occupy cells 0–31 and high halves 32–63. This keeps carry, borrow, sign handling and shifts under explicit control. Register x0 reads as zero. Cell 64 is PC, 65 is the stop flag, 66 is the internal reason, 68 holds the candidate next PC. These are **storage indices**, not guest addresses.

## One instruction

1. `step` selects the instruction source from PC. ROM uses a precomputed record index. Executable RAM uses a lazy decoder. A virtual utility fetch checks the current page.
2. The instruction record describes the operation, destination and where to read operands. In the compact format six cells suffice. Immediate limbs can be addressed through the same operand machinery as register limbs.
3. `execute` starts with PC + 4. The selected TrueType function operates on register halves or issues a memory access. A branch, JAL or JALR can replace the candidate PC.
4. The core writes the next PC. A stopped core skips further work until the outer dispatcher handles the reason.

For example, adding 1 to 0x0000ffff makes the low sum 65536. Normalisation stores low 0, carries 1 to the high half, and the following instruction observes 0x00010000.

## Instruction contract

Use RV32I integer code, ILP32, little-endian, fixed four-byte instructions. The core implements integer arithmetic and logic, shifts, signed and unsigned comparisons and branches, LUI/AUIPC, JAL/JALR, byte/halfword/word loads and stores, and sign or zero extension. FENCE is a no-op. EBREAK stops execution for the firmware protocol. The syscall interface uses a function pointer. ECALL, privileged instructions, compressed code, atomics, floating point and hardware multiplication/division are outside this target.

Use naturally aligned multi-byte accesses and four-byte instruction targets. Guest code and branch targets must fit the implemented executable regions. The resident assembler restricts JAL displacements to signed 16 bits. For farther transfers the linker sometimes uses LUI plus JALR. Check both `decode` and `dyn_decode` when changing instruction handling. Static decoding success alone says nothing about a newly uploaded binary.

## Guest byte map

Ranges below are half-open. The same value may have a different meaning on instruction fetch and on a data access.

| Range or address | Meaning | Owner |
|---|---|---|
| 0x0000–0x2780 | Startup, shell, read-only data and guest API | [link.ld](../kernel/link.ld), [shell.c](../kernel/shell.c) |
| 0x2780–0x2800 | ROM application catalogue area | [tools/build_rom.py](../tools/build_rom.py) |
| 0x2800–0x2c00 | 1 KiB executable overlay, with a separate valid text length | [aout.py](../kernel/aout.py) |
| 0x2c00–0x3100 | Session area including version, previous status and variables | [shell.c](../kernel/shell.c) |
| 0x3100–0x3500 | Unnamed image storage | [checkpoint code](../font/build.py) |
| 0x3500–0x3580 | Installed-image catalogue | [link.ld](../kernel/link.ld) |
| 0x3580–0x4180 | Three named 1 KiB image banks | [shell.c](../kernel/shell.c) |
| 0x4180–0x44c0 | Saved batch state | [link.ld](../kernel/link.ld) |
| 0x44c0–0x5000 | Working RAM, descriptors, pipe records, task frames, API and stack | [scheduler](scheduler.md) |
| 0x5400, 0x5500, 0x5600 | Command input, session flag and optional attachment | [editor launch](../font/build.py) |
| 0x5c00, 0x5c04, 0x5c08 | UART, executable seal and image transfer | [device stores](../cpu/execute.py) |
| 0x5c0c, 0x5c10, 0x5c14, 0x5c18 | Session commit, activation and bulk output ports | [device stores](../cpu/execute.py) |
| 0x6000–0x7800 | Script code and extended ROM applications | [ROM builder](../tools/build_rom.py) |
| 0x7800–0xc000 | Resident extension window. Only linked code is executable | [firmware.py](../kernel/firmware.py) |
| 0xc000–0xfc00, fetch | Three 5,120-byte virtual task regions | [paging plan](../kernel/paging_plan.py) |
| 0xc000–0xd800, data | Three 2,048-byte stage workspaces | [workspace_word](../cpu/execute.py) |
| 0x10000–0x1c000 | 32 virtual file records, 1,536 bytes apart | [disk.py](../kernel/disk.py) |
| 0x20000–0x22000, 0x22000–0x24000 | Read and write apertures for large files | [file_find.S](../kernel/file_find.S) |
| 0x24000–0x24081 | Path bytes on store. First two addresses select lookup or create on load | [pathport.py](../kernel/pathport.py) |
| 0x24081 | Incoming task offset on a resident byte store | [firmware.py](../kernel/firmware.py) |
| 0x24082–0x24083 | Foreground status and byte input, resident loads only | [foreground.py](../kernel/foreground.py) |
| 0x30000–0x3c000 | Three 16 KiB virtual line-work regions | [streams.S](../kernel/streams.S), [disk.py](../kernel/disk.py) |

## Resource accounting

The [current pool report](../copy/pool.json) counts 6,663 linked instructions and 3,528 distinct records. With six cells per record and 6,940 index cells, the pool uses 28,114 of 29,664 available cells. Adding many unique instructions can exhaust storage before the address window fills. Reusing an existing instruction still costs an index. Inspect both numbers after a firmware change.

The base guest and the editor version share a CPU generator. Check the options passed by [firmware.build](../kernel/firmware.py) before applying a constant from a different build. In particular, the path-port build enables the packed workspace and expanded dynamic budget.
