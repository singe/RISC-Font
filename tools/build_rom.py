"""Link independent RV32I ELF payloads and assemble a read-only ROM + catalogue."""
import argparse, hashlib, json, os, re, shutil, struct, subprocess
from pathlib import Path

from repo_paths import ROOT
CAT=0x2780; EXT=0x6000; END=0x7800; MAGIC=0x33505352; MAX_APPS=4
CC=os.environ.get('RV_CLANG','clang'); LD=os.environ.get('RV_LLD','ld.lld')
FLAGS=['-I',str(ROOT/'include'),'--target=riscv32-unknown-elf','-march=rv32i','-mabi=ilp32','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-msmall-data-limit=0']
def call(*args):subprocess.run([str(a) for a in args],check=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def elf(path):
    b=path.read_bytes()
    if b[:6]!=b'\x7fELF\x01\x01' or struct.unpack_from('<H',b,18)[0]!=243:
        raise ValueError(f'not a little-endian RV32 ELF: {path}')
    entry=struct.unpack_from('<I',b,24)[0]
    off=struct.unpack_from('<I',b,32)[0];sz,n,ns=struct.unpack_from('<3H',b,46)
    sections=[struct.unpack_from('<10I',b,off+i*sz) for i in range(n)]
    s=sections[ns];names=b[s[4]:s[4]+s[5]]
    result=[]
    for name,typ,flags,addr,ofs,size,*_ in sections:
        if flags&2 and size:
            result.append((names[name:].split(b'\0',1)[0].decode(),typ,flags,addr,size,b[ofs:ofs+size] if typ!=8 else b''))
    return entry,result
def pack(out,apps,firmware=None):
    out.mkdir(parents=True,exist_ok=True); ap=ROOT/'userland/programs' if out==ROOT/'terminal' else out/'programs';ap.mkdir(exist_ok=True)
    if firmware:
        if firmware.resolve()!=(out/'shell.elf').resolve():shutil.copyfile(firmware,out/'shell.elf')
    else:
        call(CC,*FLAGS,'-c',ROOT/'kernel/shell.c','-o',out/'shell.o')
        call(CC,*FLAGS,'-c',ROOT/'kernel/startup.S','-o',out/'startup.o')
        call(LD,'--no-relax','-T',ROOT/'kernel/link.ld','-o',out/'shell.elf',out/'startup.o',out/'shell.o')
    rom=bytearray(END);regions=[];entries=[]
    occupied=set()
    def add(path,name,base,fw=False):
        entry,sections=elf(path);end=base;ex=[]
        for sec,typ,flags,addr,size,data in sections:
            if fw and typ==8 and flags&1 and ((0x2c00<=addr and addr+size<=0x3100) or (0x3500<=addr and addr+size<=0x3580) or (0x4180<=addr and addr+size<=0x4a80)):continue
            if flags&1 or typ!=1:raise ValueError(f'unsupported allocated section {name}:{sec}')
            if not ((base<=addr and addr+size<=CAT) or (EXT<=addr and addr+size<=END)):raise ValueError(f'ROM full: {name}:{sec} @ {addr:#x}+{size:#x}')
            if any(i in occupied for i in range(addr,addr+size)):raise ValueError('overlapping ROM sections')
            occupied.update(range(addr,addr+size));rom[addr:addr+size]=data;end=max(end,addr+size)
            if flags&4:
                if addr%4 or size%4:raise ValueError('unaligned instruction region')
                region=dict(name=name+':'+sec,start=addr,size=size)
                regions.append(region);ex.append(region)
        if not any(r['start']<=entry<r['start']+r['size'] for r in ex) or entry%4:raise ValueError('invalid ELF entry')
        return entry,end,ex
    entry,end,_=add(out/'shell.elf','shell',0,True)
    if entry!=0:raise ValueError('firmware entry must be zero')
    fw=bytes(rom[:end]);(out/'shell.bin').write_bytes(fw)
    next_addr=(end+3)&~3
    if next_addr<EXT:next_addr=EXT
    for name,source in apps:
        obj=ap/(name+'.o');exe=ap/(name+'.elf')
        call(CC,*FLAGS,'-c',source,'-o',obj)
        call(LD,'--no-relax',f'--defsym=APP_BASE={next_addr}','-T',ROOT/'libc/app.ld','-o',exe,obj)
        ent,end,ex=add(exe,name,next_addr)
        binary=bytes(rom[next_addr:end]);(ap/(name+'.bin')).write_bytes(binary)
        entries.append(dict(name=name,base=next_addr,entry=ent,size=len(binary),text_size=sum(r['size'] for r in ex),sha256=sha(binary)))
        next_addr=(end+3)&~3
    struct.pack_into('<II',rom,CAT,MAGIC,len(entries))
    for i,e in enumerate(entries):
        struct.pack_into('<8sII',rom,CAT+8+16*i,e['name'].encode(),e['entry'],e['text_size'])
    rom=rom[:max(next_addr,CAT+8+16*len(entries))]
    (out/'rom.bin').write_bytes(rom)
    manifest=dict(format=1,rom_size=len(rom),sha256=sha(rom),catalog_address=CAT,
                  firmware=dict(size=len(fw),sha256=sha(fw)),applications=entries,exec_regions=regions)
    (out/'rom-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (out/'compiler.txt').write_text(subprocess.check_output([CC,'--version'],text=True).splitlines()[0]+'\n')
    print(f'firmware {len(fw)} bytes; apps '+', '.join(f"{e['name']}={e['size']} @ {e['base']:#x}" for e in entries))
    print(f'ROM {len(rom)} mapped bytes, {END-next_addr} bytes free in extension')
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,default=ROOT/'terminal')
    p.add_argument('--firmware',type=Path,help='reuse existing firmware ELF unchanged')
    p.add_argument('--app',action='append',metavar='NAME=SOURCE',help='replace default application list')
    a=p.parse_args()
    apps=[v.split('=',1) for v in a.app] if a.app is not None else [(n,ROOT/'userland/apps'/f'{n}.c') for n in ('fib','wc','calc','cp')]
    if not 1<=len(apps)<=MAX_APPS or any(not re.fullmatch('[a-z][a-z0-9]{0,6}',n) for n,_ in apps) or len(set(n for n,_ in apps))!=len(apps):p.error('1–4 unique app names, 1–7 lowercase ASCII letters/digits')
    pack(a.output_dir.resolve(),[(n,Path(s).resolve()) for n,s in apps],a.firmware)
