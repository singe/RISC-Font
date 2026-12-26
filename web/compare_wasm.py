"""Compare exact WASM raster, outline, checkpoint, pending flag to native FreeType."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from render import Session
root=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
data=json.loads((root/'wasm-results.json').read_text());cp=None
for case in data['cases']:
 with Session(root/'RISC-Font-v10.ttf') as f:
  raw=case.get('raw_script')
  p=raw.encode('ascii') if raw is not None else (root/case['name']).read_bytes() if case.get('name') else b''
  im,lit,_,_,cp=f.exchange(case['command'],p,cp)
  assert cp and sha(cp)==case['checkpoint_sha256'],case['command']
  assert sha(bytes(lit))==case['lit_sha256'],case['command']
  assert im.size==(case['width'],case['height']) and sha(im.tobytes())==case['raster_sha256'],case['command']
  if 'pending' in case:assert f.pending==case['pending']
print('PASS',len(data['cases']),'native/WASM exact raster, outline and checkpoint comparisons')
