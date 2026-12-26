"""Optional independent compiler test: compile LLVM IR to a flat RV32I guest.
Uses libLLVM's C API so it requires no clang or llc binary.
The generated machine code is not derived from guest.py.
"""
import ctypes as C
import ctypes.util
import os,struct
from pathlib import Path
IR=b'''target triple = "riscv32-unknown-elf"
define void @entry() nounwind {
entry:
  %x = load volatile i8, ptr inttoptr (i32 512 to ptr), align 1
  %y = load volatile i8, ptr inttoptr (i32 513 to ptr), align 1
  %s = add i8 %x, %y
  %digit = add i8 %s, -48
  store volatile i8 %digit, ptr inttoptr (i32 768 to ptr), align 1
  call void asm sideeffect "ebreak", ""()
  unreachable
}
'''
P=C.c_void_p
lib=os.getenv('LLVM_LIBRARY') or ctypes.util.find_library('LLVM-19') or ctypes.util.find_library('LLVM')
if not lib:raise RuntimeError('libLLVM with RISC-V target unavailable; set LLVM_LIBRARY')
L=C.CDLL(lib)
def fn(n,rest,*args):
 f=getattr(L,n);f.restype=rest;f.argtypes=args;return f
for n in ('TargetInfo','Target','TargetMC','AsmPrinter','AsmParser'):
 fn('LLVMInitializeRISCV'+n,None)()
ctx=fn('LLVMContextCreate',P)()
buf=fn('LLVMCreateMemoryBufferWithMemoryRangeCopy',P,C.c_char_p,C.c_size_t,C.c_char_p)(IR,len(IR),b'guest')
module=P();err=C.c_char_p()
if fn('LLVMParseIRInContext',C.c_int,P,P,C.POINTER(P),C.POINTER(C.c_char_p))(ctx,buf,C.byref(module),C.byref(err)):
 raise RuntimeError(err.value)
triple=b'riscv32-unknown-elf';target=P()
if fn('LLVMGetTargetFromTriple',C.c_int,C.c_char_p,C.POINTER(P),C.POINTER(C.c_char_p))(triple,C.byref(target),C.byref(err)):
 raise RuntimeError(err.value)
tm=fn('LLVMCreateTargetMachine',P,P,C.c_char_p,C.c_char_p,C.c_char_p,C.c_int,C.c_int,C.c_int)(target,triple,b'generic-rv32',b'',2,1,0)
out=P()
if fn('LLVMTargetMachineEmitToMemoryBuffer',C.c_int,P,P,C.c_int,C.POINTER(C.c_char_p),C.POINTER(P))(tm,module,1,C.byref(err),C.byref(out)):
 raise RuntimeError(err.value)
start=fn('LLVMGetBufferStart',P,P)(out)
size=fn('LLVMGetBufferSize',C.c_size_t,P)(out)
elf=C.string_at(start,size)
assert elf[:6]==b'\x7fELF\x01\x01'
shoff=struct.unpack_from('<I',elf,32)[0];shentsize,shnum,shstrndx=struct.unpack_from('<3H',elf,46)
sections=[struct.unpack_from('<10I',elf,shoff+i*shentsize) for i in range(shnum)]
names=sections[shstrndx]; strings=elf[names[4]:names[4]+names[5]]
for s in sections:
 name=strings[s[0]:].split(b'\0',1)[0]
 if name==b'.text':
    code=elf[s[4]:s[4]+s[5]];break
else:raise RuntimeError('no .text')
# Reject relocations in the code section since the POC loads flat bytes, not ELF.
for s in sections:
 name=strings[s[0]:].split(b'\0',1)[0]
 if name in (b'.rel.text',b'.rela.text') and s[5]:raise RuntimeError('unresolved text relocations')
Path('llvm-guest.ll').write_bytes(IR);Path('llvm-guest.o').write_bytes(elf);Path('llvm-guest.bin').write_bytes(code)
print('LLVM-generated RV32I .text:',len(code),'bytes:',code.hex())
