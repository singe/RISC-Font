"""Build a flat RFX4 guest program; this tool never modifies or opens the font."""
import argparse,struct,tempfile
from pathlib import Path
from build_rom import elf,call,CC,LD,FLAGS,ROOT
BASE=0x2800
MAX_IMAGE=192
MAGIC=b'RFX4'
def encode(exe):
    entry,sections=elf(Path(exe))
    image=bytearray(MAX_IMAGE);occupied=set();text=None;end=0
    for name,typ,flags,addr,size,data in sections:
        off=addr-BASE
        if flags&1 or typ!=1 or off<0 or off+size>MAX_IMAGE:
            raise ValueError(f'{name}: unsupported section or image exceeds {MAX_IMAGE} bytes')
        if any(i in occupied for i in range(off,off+size)):raise ValueError('overlapping sections')
        occupied.update(range(off,off+size));image[off:off+size]=data
        end=max(end,off+size)
        if flags&4:
            if text is not None or off!=0 or size%4:raise ValueError('expected one aligned text region at BASE')
            text=size
    offset=entry-BASE
    if text is None or not 0<=offset<text or offset%4:raise ValueError('invalid entry point')
    size=(end+3)&~3
    return struct.pack('<4sIII',MAGIC,size,text,offset)+image[:size]
def compile_payload(source,exe):
    with tempfile.TemporaryDirectory() as d:
        obj=Path(d)/'payload.o'
        call(CC,*FLAGS,'-c',source,'-o',obj)
        call(LD,'--no-relax',f'--defsym=APP_BASE={BASE}','-T',ROOT/'app.ld','-o',exe,obj)
    return encode(exe)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--source',type=Path);group.add_argument('--elf',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--keep-elf',type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        b=compile_payload(a.source,a.keep_elf or Path(d)/'payload.elf') if a.source else encode(a.elf)
    a.output.write_bytes(b)
    _,size,text,entry=struct.unpack('<4sIII',b[:16])
    print(f'{a.output}: {len(b)} bytes (image {size}, text {text}, entry {BASE+entry:#x})')
