"""Compile freestanding C and task IR with the LLVM 17 C API. No shell or linker at runtime."""
from stagecc import Frontend
import ctypes as c,struct
from pathlib import Path
lib=c.CDLL('libLLVM-17.so')
P,S,U,I=c.c_void_p,c.c_char_p,c.c_size_t,c.c_int
def api(name,out,*args):
    f=getattr(lib,'LLVM'+name)
    f.restype=out;f.argtypes=args
    return f
def checked(code):
    if code:raise ValueError(err.value)
for part in ('TargetInfo','Target','TargetMC','AsmPrinter'):
    api('InitializeRISCV'+part,None)()
triple=b'riscv32-unknown-elf'
target=P();err=S()
checked(api('GetTargetFromTriple',I,S,P,P)(triple,c.byref(target),c.byref(err)))
tm=api('CreateTargetMachine',P,P,S,S,S,I,I,I)(target,triple,b'generic-rv32',b'',2,1,0)
for file in sorted(list(Path('tasks').glob('*.ll'))+list(Path('tasks').glob('*.c'))):
    src=Frontend().lower(file) if file.suffix=='.c' else file.read_bytes()
    ctx=api('ContextCreate',P)()
    buf=api('CreateMemoryBufferWithMemoryRangeCopy',P,S,U,S)(src,len(src),b'task')
    mod=P();obj=P()
    checked(api('ParseIRInContext',I,P,P,P,P)(ctx,buf,c.byref(mod),c.byref(err)))
    checked(api('VerifyModule',I,P,I,P)(mod,2,c.byref(err)))
    if file.suffix=='.c':
        opts=api('CreatePassBuilderOptions',P)()
        failed=api('RunPasses',P,P,S,P,P)(mod,b'mem2reg,simplifycfg,early-cse,simplifycfg',tm,opts)
        assert not failed
        api('DisposePassBuilderOptions',None,P)(opts)
        checked(api('VerifyModule',I,P,I,P)(mod,2,c.byref(err)))
    checked(api('TargetMachineEmitToMemoryBuffer',I,P,P,I,P,P)(tm,mod,1,c.byref(err),c.byref(obj)))
    elf=c.string_at(api('GetBufferStart',P,P)(obj),api('GetBufferSize',U,P)(obj))
    assert elf[:6]==b'\x7fELF\x01\x01' and elf[18:20]==b'\xf3\0'
    off=struct.unpack_from('<I',elf,32)[0]
    size,count,idx=struct.unpack_from('<HHH',elf,46)
    sections=[struct.unpack_from('<10I',elf,off+i*size) for i in range(count)]
    def data(h):return elf[h[4]:h[4]+h[5]]
    names=data(sections[idx])
    assert not any(h[1] in (4,9) and h[5] and sections[h[7]][2]&4 for h in sections),'unexpected relocation'
    text,=[data(h) for h in sections if names[h[0]:].split(b'\0')[0]==b'.text']
    assert text and len(text)%4==0
    file.with_suffix('.bin').write_bytes(text)
    print(file,len(text))
