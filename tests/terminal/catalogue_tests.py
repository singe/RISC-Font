"""Differential named-program catalogue tests. Native oracle is test only."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,struct,tempfile
from pathlib import Path
from terminal.render import Session
from session_tests import oracle
from verify import expected_pixels,visible
from runtime_tests import asm_payload
from tools.rfxpack import compile_payload

FONT=ROOT/'terminal/RISC-Font-v10.ttf'
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 before=sha(FONT.read_bytes()); tests=[]; faults=[];cp=None
 def tx(command,expected,payload=b'',old=None,commit=True):
  nonlocal cp
  initial=cp if old is None else old
  out,steps,want=oracle(command,payload,initial);assert out==expected,(command,out,expected)
  with Session(FONT) as f:im,lit,ms,ver,new=f.exchange(command,payload,initial)
  assert lit==expected_pixels(out),(command,out,visible(lit))
  assert new==want,(command,'checkpoint mismatch',sha(new or b''),sha(want or b''))
  assert bool(new)==commit,(command,'commit',bool(new))
  tests.append(dict(command=command,output=out.decode('ascii',errors='backslashreplace'),steps=steps,ms=round(ms,3),payload_bytes=len(payload),checkpoint_sha256=sha(new) if new else None,checkpoint_bytes=len(new or b''),freetype=ver))
  print(tests[-1],flush=True)
  if new:cp=new
  return new
 def image(name):return (ROOT/'userland/named'/f'{name}.rfx').read_bytes()
 tx('writeln a FIRST',b'');tx('writeln a SECOND',b'')
 for name in ['rcat','rgrep','rwc']:tx('load '+name,b'LOADED\n',image(name))
 installed=cp
 tx('programs',b'fib wc calc cp rcat rgrep rwc\n')
 tx('rcat a',b'FIRST\nSECOND\n')
 tx('run rcat a',b'FIRST\nSECOND\n')
 tx('rcat a | rgrep FIRST | rwc',b'1 1 6\n')
 tx('rgrep SECOND < a > b',b'');tx('cat b',b'SECOND\n')
 tx('load extra',b'CAT FULL\n',image('rcat'));tx('status',b'1\n')
 tx('load rgrep',b'BAD IMAGE\n',b'NOPE');tx('rcat a | rgrep FIRST | rwc',b'1 1 6\n')
 tx('load BAD',b'BAD NAME\n',image('rcat'))
 tx('load',b'LOADED\n',(ROOT/'userland/payloads/hello.rfx').read_bytes());tx('exec WORLD',b'HELLO WORLD\n')
 tx('rcat a | rgrep FIRST | rwc',b'1 1 6\n')
 tx('unload rgrep',b'UNLOADED\n');tx('rgrep FIRST',b'ERR\n');tx('status',b'127\n')
 tx('programs',b'fib wc calc cp rcat rwc\n')
 # Supply a genuinely new independently compiled image after the final font is built.
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);src=p/'new.c';exe=p/'new.elf'
  src.write_text('#include "'+str(ROOT/'include/api.h')+'"\nAPP_ENTRY int app_main(const struct RiscAPI*a,const char*p){a->puts("NEW ");a->puts(p);a->putc(10);return 42;}\n')
  fresh=compile_payload(src,exe)
  tx('load fresh',b'LOADED\n',fresh);tx('fresh WORLD',b'NEW WORLD\n');tx('status',b'42\n')
  tx('run fresh AGAIN',b'NEW AGAIN\n')
  # A second independent branch of the same checkpoint retains the original program.
  tx('rcat a | rgrep FIRST | rwc',b'1 1 6\n',old=installed)
  tx('unload rgrep',b'UNLOADED\n')
  bad=asm_payload('li t0,0x3580\nsw zero,0(t0)\nret',p)
  tx('load bad',b'LOADED\n',bad)
  prior=cp
  with Session(FONT) as f:
   _,lit,ms,ver,new=f.exchange('bad',checkpoint=prior)
   assert new is None and visible(lit)[0].startswith('FAULT'),(new,visible(lit))
   faults.append(dict(case='attempted direct write to persistent executable bank',display=visible(lit)[0]))
  tx('rcat a',b'FIRST\nSECOND\n')
  # Illegal instruction after guest file write must not commit.
  src.write_text('#include "'+str(ROOT/'include/api.h')+'"\nAPP_ENTRY int app_main(const struct RiscAPI*a,const char*p){a->write_file("a","BROKEN");__asm__ volatile(".word 0xffffffff");return 0;}\n')
  bad=compile_payload(src,exe);tx('load bad',b'LOADED\n',bad)
  prior=cp
  with Session(FONT) as f:
   _,lit,ms,ver,new=f.exchange('bad',checkpoint=prior)
   assert new is None and visible(lit)[0].startswith('FAULT')
   faults.append(dict(case='fault after file write rolls back',display=visible(lit)[0]))
  tx('rcat a',b'FIRST\nSECOND\n')
 # Malformed size, duplicate names, and invalid legacy size are rejected.
 for offset,val in [(0x90c,1028),(0x910,0),(0x900,1028)]:
  m=bytearray(installed);struct.pack_into('<I',m,offset,val);tx('',b'BAD STATE\n',old=bytes(m),commit=False)
 m=bytearray(installed);m[0x924:0x92c]=m[0x904:0x90c];tx('',b'BAD STATE\n',old=bytes(m),commit=False)
 # Import the previous wire format in the guest, with no host decoding/migration.
 legacy=(ROOT/'tests/fixtures/v07-session.bin').read_bytes()
 tx('cat old',b'FIRST\nSECOND\n',old=legacy);tx('get x',b'SEVEN\n');tx('exec old',b'2 2 13\n')
 # Maximum-size image and slot reuse; last byte must survive.
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);probe=asm_payload('li t0,0x2bff\nlbu a0,0(t0)\nret',p)
  raw=probe[16:]+bytes(1024-len(probe[16:])-1)+b'\xff'
  maximg=struct.pack('<4sIII',b'RFX4',1024,struct.unpack_from('<I',probe,8)[0],0)+raw
  tx('load max',b'LOADED\n',maximg);tx('max',b'');tx('status',b'255\n')
 tx('unload',b'UNLOADED\n');tx('exec',b'NO IMAGE\n')
 # Byte-exact state and no hint negative control.
 with Session(FONT) as f:
  *_,new=f.exchange('',checkpoint=cp);assert new==cp
  _,lit,_,_,new=f._draw('echo HELLO',False,b'',cp,True);assert not any(lit) and new is None
 assert sha(FONT.read_bytes())==before
 (ROOT/'catalogue-results.json').write_text(json.dumps(dict(font_sha256=before,tests=tests,faults=faults,legacy_v07_sha256=sha(legacy)),indent=2)+'\n')
 print('PASS',len(tests),'named-catalogue differential transactions,',len(faults),'fault checks, legacy migration and unchanged-font proof')
if __name__=='__main__':main()
