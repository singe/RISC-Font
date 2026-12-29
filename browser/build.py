from pathlib import Path
import base64,hashlib,os,sys,json,html
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'../carbon')
from page import renderer
from fixture import fixture,pipeline
font=Path('../copy/Copy1361.ttf').read_bytes()
assert hashlib.sha256(font).hexdigest()=='0f3adafcbf0aeea7436865f2470a0c19d19acab99e299073c0bd7bf547704a87'
def enc(b):return base64.b64encode(b).decode()
out=Path('page.html').read_text()
for key,value in dict(FONT=enc(font),FT=enc(renderer()),HB=enc(Path('hb.wasm').read_bytes()),
 ENGINE=Path('engine.js').read_text(),PROMPT=json.dumps(Path('../copy/Prompts.txt').read_text()),
 EXAMPLE=json.dumps(';'.join(fixture()[0]+['stat big',pipeline,'status','stat result','fsck'])+';'),
 LICENSE=html.escape('\n'.join(Path(k+'-LICENSE').read_text() for k in ['HarfBuzz','FreeType']))).items():
 out=out.replace('@@'+key+'@@',value)
Path('Carbon-Copy-Web.html').write_text(out)
