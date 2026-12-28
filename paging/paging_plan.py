"""Choose a two-page cut without changing the linked guest program."""
import struct
def boundary(raw):
    size=len(raw)
    if size<=800:return size
    if size>1600 or size%4:raise ValueError("program exceeds two frames or is unaligned")
    edges=[]
    returns=set()
    for pc,(w,) in enumerate(struct.iter_unpack('<I',raw)):
        pc*=4
        if w==0x8067:returns.add(pc+4)
        op=w&127
        if op==99:
            off=-(w>>31)*4096+((w>>7&1)<<11)+((w>>25&63)<<5)+((w>>8&15)<<1)
        elif op==111:
            off=-(w>>31)*1048576+((w>>12&255)<<12)+((w>>20&1)<<11)+((w>>21&1023)<<1)
        else:continue
        edges.append((pc,pc+off))
    def cost(cut):
        # Back edges often repeat. Prefer a return boundary on a tie.
        return (sum(4 if dst<src else 1 for src,dst in edges if (src<cut)!=(dst<cut)),
                cut not in returns,abs(2*cut-size))
    return min(range(size-800,801,4),key=cost)
