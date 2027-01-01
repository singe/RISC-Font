"""Plan a variable number of pages over a linked RV32I image."""
import struct
FRAME,STRIDE,TABLE=800,5120,65432
def plan(raw):
    size=len(raw)
    if not 0<size<=STRIDE or size%4:raise ValueError('invalid virtual image size')
    if size<=FRAME:return [0,size]
    # A difference array counts direct branch edges cut at each boundary.
    delta=[0]*(size+8)
    returns=set()
    for i,(w,) in enumerate(struct.iter_unpack('<I',raw)):
        pc=i*4
        if w==0x8067:returns.add(pc+4)
        op=w&127
        if op==99:
            off=-(w>>31)*4096+((w>>7&1)<<11)+((w>>25&63)<<5)+((w>>8&15)<<1)
        elif op==111:
            off=-(w>>31)*1048576+((w>>12&255)<<12)+((w>>20&1)<<11)+((w>>21&1023)<<1)
        else:continue
        if not 0<=pc+off<size:raise ValueError('branch outside image')
        lo,hi=sorted((pc,pc+off))
        weight=4 if off<0 else 1
        delta[lo+4]+=weight;delta[hi+4]-=weight
    cost=0
    best={0:(0,[])}
    for end in range(4,size+1,4):
        cost+=delta[end]
        # Prefer fewer crossings, especially back edges. Each extra page
        # costs a refill. Minimize fragmentation among equivalent plans.
        fee=0 if end==size else 20+cost*10+int(end not in returns)*3
        start=min(range(max(0,end-FRAME),end,4),key=lambda a:best[a][0]+(end-a)**2/FRAME**2)
        best[end]=(best[start][0]+fee+(end-start)**2/FRAME**2,best[start][1]+[start])
    return best[size][1]+[size]

def catalogue(tasks,names):
    # Each ID points at a zero followed by exclusive ends. The cell
    # immediately before the ID stores the total length for bounds checks.
    table=[];apps={}
    for name in names:
        data=(tasks/(name+'.bin')).read_bytes()
        bounds=plan(data)
        apps[name]=dict(id=len(table)+1,bytes=len(data),pages=len(bounds)-1,bounds=bounds)
        table.extend([len(data),*bounds])
    if TABLE+len(table)>65535:raise ValueError('page table exceeds TrueType storage')
    return table,apps
