"""Real-glyph, independent mini-rv32ima differential checks for the v0.9 shell.
The Python assertions state the intended behavior; neither host interprets
the script. Each render yields the actual pixel geometry and opaque state.
"""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,struct,tempfile
from pathlib import Path
from terminal.render import Session
from verify import expected_pixels,visible
from session_tests import oracle
from tools.rfxpack import compile_payload
from runtime_tests import wrap
FONT=ROOT/'terminal/RISC-Font-v10.ttf'
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 tests=[];faults=[];cp=None
 def tx(command,expected,payload=b'',old=None):
  nonlocal cp
  initial=cp if old is None else old
  out,steps,want=oracle(command,payload,initial)
  assert out==expected,(command,out,expected)
  with Session(FONT) as f:_,lit,ms,ver,actual=f.exchange(command,payload,initial)
  assert lit==expected_pixels(out),(command,steps,visible(lit),out)
  assert actual==want and actual is not None,(command,'checkpoint mismatch')
  tests.append(dict(command=command,output=out.decode('ascii',errors='backslashreplace'),steps=steps,ms=round(ms,3),checkpoint_sha256=sha(actual),payload_bytes=len(payload),freetype=ver))
  print(tests[-1],flush=True);cp=actual;return actual
 # Literal quotes, metacharacters, escapes, and variable expansion.
 for cmd,out in [
  ('echo "A;B | C > D"',b'A;B | C > D\n'),
  ("echo 'A $x'",b'A $x\n'),('echo "A\\"B"',b'A"B\n'),
  ('echo A\\ B\\;C',b'A B;C\n'),('echo A\\|B',b'A|B\n'),
  ('set x "HELLO WORLD"',b''),('echo "$x"',b'HELLO WORLD\n'),
  ('echo ${x}!',b'HELLO WORLD!\n'),('echo "$missing"',b'\n'),
  ('echo \'$x\'',b'$x\n'),('echo \\$x',b'$x\n'),
  ('set y "A|B;C"',b''),('echo "$y"',b'A|B;C\n'),
  ('echo "$y" | wc',b'1 1 6\n'),
  ('echo HELLO\necho WORLD',b'HELLO\nWORLD\n'),
 ]:tx(cmd,out)
 # Exit status and short-circuit semantics. Skipped commands do not mutate.
 for cmd,out in [
  ('false && echo NO || echo YES',b'YES\n'),
  ('true || echo NO && echo YES',b'YES\n'),
  ('false;echo $?',b'1\n'),('bogus;echo $?',b'ERR\n127\n'),
  ('cat missing || echo FALLBACK',b'ERR\nFALLBACK\n'),
  ('true && echo YES',b'YES\n'),('false && write skip BAD',b''),
  ('status',b'1\n'),('cat skip',b'ERR\n'),
  ('echo X || wc',b'X\n'),('false || false',b''),
  ('status',b'1\n'),('echo A;status',b'A\n0\n'),
  ('sum 10;status',b'ERR\n2\n'),('rm absent;status',b'ERR\n1\n'),
 ]:tx(cmd,out)
 # Quoted pattern and redirects, literal operators in persistent files.
 for cmd,out in [
  ('write q "A;B | C > D"',b''),('cat q',b'A;B | C > D\n'),
  ('echo "A B" > "out"',b''),('grep "A B" out',b'A B\n'),
  ('echo \\| | wc',b'1 1 2\n'),('cat < "out"',b'A B\n'),
  ('echo X > "too long"',b'REDIR ERR\n'),
  ("write s 'false || echo YES'",b''),('source s',b'YES\n'),
  ("write s 'write s X;echo SAFE'",b''),('source s',b'SAFE\n'),('cat s',b'X\n'),
  ("write s 'source s'",b''),('source s',b'SCRIPT ERR\n'),
  ('source missing',b'ERR\n'),
 ]:tx(cmd,out)
 # Independent argv app compiled after immutable font creation, using the SDK.
 before=sha(FONT.read_bytes())
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);b=compile_payload(ROOT/'userland/named/args.c',p/'args.elf',crt=True)
  tx('load args',b'LOADED\n',b)
  tx('args "two words" "" xyz',b'9:two words\n0:\n3:xyz\n')
  tx('args a b',b'1:a\n1:b\n')
  tx('args "$x"',b'11:HELLO WORLD\n')
  tx('args A""B ""',b'2:AB\n0:\n')
  tx('args "|;" \\ ',b'2:|;\n1: \n')
  tx('load',b'LOADED\n',(ROOT/'userland/payloads/hello.rfx').read_bytes())
  tx('exec "TWO WORDS"',b'HELLO TWO WORDS\n')
  tx('status',b'23\n')
 # Parse errors are ordinary status errors, never native interpreter escape.
 for cmd in ['echo "unclosed','echo ${bad','true &&','&& echo BAD','echo X & echo Y','echo X\\']:
  tx(cmd,b'SCRIPT ERR\n');tx('status',b'2\n')
 # Genuine saved v0.8 checkpoint, no conversion by host, full catalogue.
 old=(ROOT/'tests/fixtures/v08-session.bin').read_bytes()
 restored=tx('',b'',old=old);assert restored[:4]==old[:4] and restored[4:8]==struct.pack('<I',3) and restored[8:5504]==old[8:] and restored[5504:]==bytes(832)
 tx('programs',b'fib wc calc cp rcat rgrep rwc\n')
 tx('rcat demo | rgrep FIRST | rwc',b'1 1 6\n')
 tx('set x FIRST',b'')
 tx('rgrep FIRST demo && echo OK',b'FIRST\nOK\n')
 tx('grep "$x" demo | wc',b'1 1 6\n')
 tx('rcat demo | rgrep "$x"',b'FIRST\n')
 tx('rgrep "$x" demo | rwc',b'1 1 6\n')
 tx("""write s 'grep "$x" demo'""",b'')
 tx('source s',b'FIRST\n')
 # Fault in extension or excessive script workload must not publish state.
 prior=cp
 with Session(FONT) as f:
  _,lit,ms,_,new=f.exchange('rcat demo | rgrep "$x" | rwc',checkpoint=prior)
  assert new is None and visible(lit)[0].startswith('LIMIT'),(visible(lit),new)
  faults.append(dict(case='three independent external stages plus variable expansion exceeds budget',glyph=visible(lit)[0],ms=round(ms,3)))
 tx('cat demo',b'FIRST\nSECOND\n')
 # Program tries to store into read-only v0.9 extension.
 with tempfile.TemporaryDirectory() as d:
  from runtime_tests import asm_payload
  probe=asm_payload('li t0,0x6000\nsw zero,0(t0)\nret',Path(d))
  tx('load',b'LOADED\n',probe)
  with Session(FONT) as f:
   _,lit,ms,_,new=f.exchange('exec',checkpoint=cp)
   assert new is None and visible(lit)[0].startswith('FAULT'),visible(lit)
   faults.append(dict(case='guest RAM-origin write into script ROM',glyph=visible(lit)[0],ms=round(ms,3)))
 assert sha(FONT.read_bytes())==before
 (ROOT/'script-results.json').write_text(json.dumps(dict(font_sha256=before,tests=tests,faults=faults,legacy_v08_sha256=sha(old)),indent=2)+'\n')
 print('PASS',len(tests),'script/argv/compatibility differential transactions,',len(faults),'boundedness and fault probes')
if __name__=='__main__':main()
