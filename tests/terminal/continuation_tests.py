"""Verify guest-only scheduling against the independent RV32I oracle."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import json,struct,hashlib
from pathlib import Path
from terminal.render import Session
from session_tests import oracle
from verify import expected_pixels,visible
cases=[]
def test():
 cp=None;pending=False
 with Session() as f:
  def tx(cmd,payload=b'',expected=None,old=None):
   nonlocal cp,pending
   initial=old if old is not None else cp
   out,steps,want=oracle(cmd,payload,initial)
   _,lit,ms,_,actual=f.exchange(cmd,payload,initial)
   assert actual is not None and actual==want,(cmd,steps,visible(lit),out)
   assert lit==expected_pixels(out),(cmd,out,visible(lit))
   if expected is not None:assert out==expected,(cmd,out,expected)
   cp=actual;pending=f.pending
   assert pending==bool(struct.unpack_from('<I',cp,5512)[0])
   cases.append(dict(cmd=cmd,steps=steps,out=out.decode('ascii','backslashreplace'),pending=pending,sha256=hashlib.sha256(cp).hexdigest()))
   return out
  def drive():
   out=b'';n=0
   while pending:
    out+=tx('resume');n+=1;assert n<1024
   return out,n
  old=(ROOT/'tests/fixtures/v09-session.bin').read_bytes()
  tx('',old=old,expected=b'');assert cp[8:5504]==old[8:] and cp[5504:]==bytes(832)
  tx("writeln s 'rcat demo | rgrep \"$x\" | rwc'",expected=b'')
  tx("writeln s 'false || echo DONE'",expected=b'')
  tx('batch s',expected=b'JOB READY\n');assert pending
  tx('resume');tx('resume');saved=cp;assert pending
  tx('',expected=b'');assert cp==saved and pending
  tx('echo NO',expected=b'JOB BUSY\n');assert cp==saved
  tx('cancel',expected=b'CANCELLED\n');assert not pending
  tx('status',expected=b'130\n')
  tx('',old=saved,expected=b'');assert cp==saved and pending
  out,n=drive();assert out==b'1 1 6\nDONE\n',out
  print('Saved script, pipeline checkpoint branching, cancel and resume:',n,'remaining renders',out)
  tx('batch -',expected=b'JOB READY\n');out,n=drive();assert out==b'1 1 6\nDONE\n',out
  print('Rerun saved script:',n,'renders')
  script=b'echo X;'*54+b';'*6;assert len(script)==384
  tx('batch',script,expected=b'JOB READY\n');out,n=drive();assert out==b'X\n'*54,(len(out),out[:50])
  print('384-byte script:',n,'resume renders, 54 outputs')
  for script in [b'A'*385,b'echo X\0',b'\xff']:
   tx('batch',script,expected=b'JOB ERR\n');assert not pending
  tx('batch',b'source s;false || echo NEXT',expected=b'JOB READY\n');out,n=drive();assert out==b'SCRIPT ERR\nNEXT\n' or out==b'JOB CMD\nNEXT\n',out
  # Corrupt continuation length: no commit and exact BAD STATE raster.
  bad=bytearray(cp);struct.pack_into('<I',bad,5504,385)
  _,lit,_,_,new=f.exchange('',checkpoint=bad);assert new is None and lit==expected_pixels(b'BAD STATE\n')
  # Independent standalone apps, loaded without regenerating the font.
  cp=None
  for name in ['rsort','runiq','rtr']:tx('load '+name,(ROOT/'userland/named'/f'{name}.rfx').read_bytes(),expected=b'LOADED\n')
  for value in ['B','A','A']:tx('writeln a '+value,expected=b'')
  tx('batch',b'rsort a | runiq | rtr A X',expected=b'JOB READY\n');out,n=drive();assert out==b'X\nB\n',out
  print('Independent sorted/unique/translated pipeline:',n,'resumes',out)
  # A native fault must not commit, including while resuming a job.
  from runtime_tests import wrap
  tx('load',wrap(struct.pack('<I',0xffffffff)),expected=b'LOADED\n')
  tx('batch',b'write keep SAFE;exec;echo NO',expected=b'JOB READY\n')
  tx('resume');tx('resume');tx('resume');saved=cp;assert pending
  try:
   _,lit,_,_,new=f.exchange('resume',checkpoint=saved);assert new is None
  except RuntimeError:pass
  tx('cancel',old=saved,expected=b'CANCELLED\n');tx('cat keep',expected=b'SAFE\n')
  print('Fault during stage leaves prior checkpoint usable')
 print('PASS',len(cases),'continuation transactions')
 (ROOT/'continuation-results.json').write_text(json.dumps(cases,indent=2))
if __name__=='__main__':test()
