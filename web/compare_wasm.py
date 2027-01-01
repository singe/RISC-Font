"""Compare exact WASM raster, outline, checkpoint, pending flag to native FreeType."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from terminal.render import Session
root=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
# No argument: prefer fresh local results; otherwise compare against the
# original v1.0 evidence. An explicit input is supported for other runs.
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--results',type=Path,help='WASM renderer result JSON')
args=parser.parse_args()
fresh=root/'wasm-results.json'
results=args.results or (fresh if fresh.exists() else root/'evidence/v1.0/wasm-results.json')
data=json.loads(results.read_text());cp=None
for case in data['cases']:
 with Session(root/'terminal/RISC-Font-v10.ttf') as f:
  raw=case.get('raw_script')
  p=raw.encode('ascii') if raw is not None else (root/'userland'/case['name']).read_bytes() if case.get('name') else b''
  im,lit,_,_,cp=f.exchange(case['command'],p,cp)
  assert cp and sha(cp)==case['checkpoint_sha256'],case['command']
  assert sha(bytes(lit))==case['lit_sha256'],case['command']
  assert im.size==(case['width'],case['height']) and sha(im.tobytes())==case['raster_sha256'],case['command']
  if 'pending' in case:assert f.pending==case['pending']
print('PASS',len(data['cases']),'native/WASM exact raster, outline and checkpoint comparisons')
