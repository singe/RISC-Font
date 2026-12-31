"""Compile and link ordinary C with an external cross compiler. Only pack ELF text."""
import hashlib, os, shlex, struct, subprocess, tempfile, shutil, sys
from pathlib import Path

def extract(elf,base):
    def require(ok,why):
        if not ok: raise ValueError(why)
    require(elf[:7]==b'\x7fELF\x01\x01\x01' and struct.unpack_from('<HH',elf,16)==(2,243),'expected RV32 executable')
    entry,_,off,flags=struct.unpack_from('<4I',elf,24)
    require(entry==base and flags==0,'entry must start text, with RV32I soft float ABI')
    size,count,idx=struct.unpack_from('<HHH',elf,46)
    sections=[struct.unpack_from('<10I',elf,off+i*size) for i in range(count)]
    def data(h):return elf[h[4]:h[4]+h[5]]
    names=data(sections[idx])
    text=None
    for h in sections:
        name=names[h[0]:].split(b'\0')[0]
        if not h[5]: continue
        require(h[1] not in (4,9),'unexpected relocation')
        if h[2]&2:
            require(name==b'.text' and h[1]==1 and h[2]==6 and h[3]==base and text is None,
                    f'unexpected allocated section {name!r}, only .text is supported')
            text=data(h)
            require(len(text)==h[5] and not len(text)%4,'truncated or compressed text')
    require(text and all(b&3==3 for b in text[::4]),'expected fixed-width RV32I code')
    return text

def compile_stage(source):
    cc=shlex.split(os.environ['RVCC']) if 'RVCC' in os.environ else (['zig','cc'] if shutil.which('zig') else [sys.executable,'-m','ziglang','cc'])
    zig=cc[-1]=='cc' and any(Path(x).name in ('zig','ziglang') or x=='ziglang' for x in cc)
    clang='clang' in Path(cc[0]).name
    target=['-target','riscv32-freestanding','-mcpu=generic_rv32'] if zig else (
        (['--target=riscv32-unknown-elf','-fuse-ld=lld'] if clang else [])+
        ['-march=rv32i','-mabi=ilp32','-nostdlib','-static','-fno-pic'])
    flags=['-std=c11','-Wall','-Werror','-Oz' if zig or clang else '-Os','-mno-relax',
           '-ffreestanding','-fno-stack-protector','-fno-sanitize=all','-ffunction-sections','-fno-jump-tables',
           '-fno-unwind-tables','-fno-asynchronous-unwind-tables']
    with tempfile.TemporaryDirectory() as td:
        script=Path(td)/'link.ld'
        output=Path(td)/'stage.elf'
        check=Path(td)/'check.c'
        check.write_text('#include "stage.h"\nextern unsigned '+source.stem+'(stream,stream,byte **,byte *);\n#include "'+source.name+'"\n')
        def link(base):
            script.write_text(Path(__file__).resolve().with_name('stage.ld').read_text().replace('. = 0;',f'. = {base};').replace('ENTRYNAME',source.stem))
            runtime=[] if zig else shlex.split(os.environ.get('RVLIB','-lgcc'))
            cmd=cc+target+flags+['-I'+str(source.resolve().parent),str(check),'-Wl,-T,'+str(script),'-Wl,-e,'+source.stem,'-Wl,--gc-sections']+runtime+['-o',str(output)]
            subprocess.run(cmd,check=True)
            return extract(output.read_bytes(),base)
        raw=link(0)
        if raw!=link(4096): raise ValueError('stage contains address-dependent code')
        return raw

if __name__=='__main__':
    for source in sorted((Path(__file__).resolve().parent/'tasks').glob('*.c')):
        raw=compile_stage(source)
        source.with_suffix('.bin').write_bytes(raw)
        print(source,len(raw),hashlib.sha256(raw).hexdigest())
