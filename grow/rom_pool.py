"""Pack immutable RV32I descriptors. The writable RAM decode cache stays separate."""
def pack(decoded, end, base, split, upper, limit, rom_end, ext_base, ceiling):
    count=(rom_end+end-ext_base)//4
    first=base+count
    if first>split:raise ValueError("instruction index overlaps packed data")
    index=[0]*count
    banks=[[],[]]
    unique={}
    def intern(key):
        if key in unique:return unique[key]
        bank=0 if first+len(banks[0])+6<=split else 1
        start=(first,upper)[bank]+len(banks[bank])
        if start+6>(split,limit)[bank]:
            raise ValueError("decoded ROM pool full")
        op,rd,r1,r2,il,ih,mode=key
        banks[bank].extend([op,rd,r1,start+4 if mode else r2,il,ih])
        unique[key]=start
        return start
    trap=intern((0,)*7)
    for addr,(name,fields) in sorted(decoded.items()):
        if addr%4 or not (0<=addr<rom_end or ext_base<=addr<end):
            raise ValueError(f"invalid ROM address {addr:#x}")
        pos=(addr if addr<rom_end else rom_end+addr-ext_base)//4
        index[pos]=intern(fields)
    index=[slot or trap for slot in index]
    # Check every emitted pointer and operand, including each unused PC.
    for i,ptr in enumerate(index):
        addr=i*4 if i*4<rom_end else i*4-rom_end+ext_base
        bank,start=(banks[0],first) if ptr<split else (banks[1],upper)
        offset=ptr-start
        assert offset>=0 and offset%6==0
        actual=bank[offset:offset+6]
        if addr not in decoded:
            assert ptr==trap and actual==[0]*6
        else:
            op,rd,r1,r2,il,ih,mode=decoded[addr][1]
            assert actual==[op,rd,r1,ptr+4 if mode else r2,il,ih]
    # Every additional PC costs one cell, plus six if it needs a new record.
    def fits(n):
        return first+n<=split and len(unique)+n<=(split-first-n)//6+(limit-upper)//6
    extra=0
    while end+4*(extra+1)<=ceiling and fits(extra+1):extra+=1
    stats=dict(rom_bytes=end,executable_bytes=len(decoded)*4,addresses=count,
               instructions=len(decoded),distinct=len(unique)-1,index_cells=count,
               record_cells=6*len(unique),used_cells=count+6*len(unique),
               available_cells=split-base+limit-upper,additional_unique_bytes=4*extra,
               address_headroom=ceiling-end,trap=trap)
    return [(base,index),(first,banks[0]),(upper,banks[1])],stats
