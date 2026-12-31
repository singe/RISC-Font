"""Build a flat RFX4 guest program; this tool never modifies or opens the font."""
import argparse,struct,tempfile
from pathlib import Path
from repo_paths import ROOT
from tools.build_rom import elf,call,CC,LD,FLAGS
BASE=0x2800
MAX_IMAGE=1024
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
def compile_payload(source,exe,crt=False):
    with tempfile.TemporaryDirectory() as d:
        obj=Path(d)/'payload.o'
        opts=['-ffunction-sections','-fdata-sections']
        call(CC,*FLAGS,*opts,'-c',source,'-o',obj)
        objects=[obj]
        if crt:
            for name in ('crt0','minicrt'):
                o=Path(d)/(name+'.o')
                call(CC,*FLAGS,*opts,'-c',ROOT/'libc'/(name+'.c'),'-o',o);objects.append(o)
        call(LD,'--no-relax','--gc-sections',f'--defsym=APP_BASE={BASE}','-T',ROOT/'libc/app.ld','-o',exe,*objects)
    return encode(exe)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--source',type=Path);group.add_argument('--elf',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--keep-elf',type=Path)
    p.add_argument('--crt',action='store_true',help='link argv startup and minimal C runtime for risc_main')
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        b=compile_payload(a.source,a.keep_elf or Path(d)/'payload.elf',a.crt) if a.source else encode(a.elf)
    a.output.write_bytes(b)
    _,size,text,entry=struct.unpack('<4sIII',b[:16])
    print(f'{a.output}: {len(b)} bytes (image {size}, text {text}, entry {BASE+entry:#x})')
