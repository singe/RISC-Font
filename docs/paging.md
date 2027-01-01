# Virtual memory, paging and executable banks

[Manual](README.md) · [CPU map](cpu.md) · [Scheduler](scheduler.md) · [Disk](filesystem.md)

The interpreter dispatches on access type and address. Instruction fetch can use a utility page where a data load at the same numeric address reads workspace. There is no general-purpose MMU, user page protection or disk swap. Three mechanisms solve three different space problems.

## Resident utility fetch

The C utility catalogue in [banks.json](../copy/banks.json) stores code lengths and exclusive page ends. Slot bases are 0xc000, 0xd400 and 0xe800, a stride of 5,120 bytes. This lets a utility branch within a continuous address range even when its decoded representation cannot fit in one frame.

[The planner](../kernel/paging_plan.py) reads linked four-byte instructions. Each decoded record takes six cells. A 1,200-cell frame therefore holds 200 instructions, or **800 bytes of text**. A fixed cut every 800 bytes might put a loop branch and its target in different pages. Dynamic programming considers all aligned cuts that fit. Each interior cut costs 20 plus ten times the weight of crossing direct edges, plus three unless it follows a return. A backward edge weighs four, a forward edge one. A squared fill term discourages uneven splits. This approximates locality without a workload profile.

### Worked fetch

For `table` in slot 1, PC 0xd658 is 600 bytes past 0xd400. The table at storage 65432 holds length 1860 immediately before ID 53. The boundaries are 0, 496, 1188 and 1860. Offset 600 falls in page 1, key 54. Its instruction index within the page is (600 − 496) / 4 = 26. Offset 1188 belongs to page 2. Offset 1860 is outside the image.

1. [step](../font/build_font.py) checks the image and active interval. An in-range fetch uses the active frame at storage 60264 + 1200 × slot.
2. [select](../font/build.py) checks three backing frames per slot. They start at twilight points 39000, 43000 and 47000 plus 1200 × slot. A hit updates recency. On a miss an empty frame wins, otherwise the victim is 3 − MRU − PREV, the remaining way among 0, 1 and 2.
3. The request travels via mailbox 10, 13 or 16. A continuation supplies the matching component, checks identity and length, relocates records and publishes the tag after the load. The fetch must resume at the original PC. A premature tag would make stale code appear valid.

When investigating refill loops inspect WANT, TAG, FAULTLOG, HITLOG and EVICTLOG in [the builder](../font/build.py). Check the planner output before increasing the frame budget.

## Uploaded executable switch

Disk applications share one link address, 0x2800. They use a different mechanism. [aout.py](../kernel/aout.py) packs three immutable 1 KiB images into points 27416–28951, two bytes per point. The private 2 KiB workspaces occupy 29360–32431. These ranges do not overlap the continuation frame.

On a switch the resident code stores the incoming queue offset to 0x24081. For a changed executable the handler restores the image, sets the text length and invalidates the lazy decode cache. Only then is a return to the saved application PC meaningful. A pointer into read-only data has the same dependency. Do not pass such a pointer to another program.

## Data windows

Three virtual line regions of 16 KiB each use packed storage. Some backing points also serve as code cache. [disk.py](../kernel/disk.py) invalidates affected tags when reusing that space. The two 8 KiB file windows instead translate through directory records and block numbers. Neither a line region nor a file mapping gives an application more stack.
