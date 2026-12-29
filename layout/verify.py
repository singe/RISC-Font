"""Release integrity checks and human-readable figures from recorded runs."""
import json,base64,hashlib,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sha=lambda b:hashlib.sha256(b).hexdigest()
page=Path('Proof.html').read_text()
config=json.loads(page.split('<script type=application/json id=assets>')[1].split('</script>')[0])
font=base64.b64decode(config['font'])
assert font==Path('../copy/Copy1361.ttf').read_bytes()
assert sha(font)=='0f3adafcbf0aeea7436865f2470a0c19d19acab99e299073c0bd7bf547704a87'
assert base64.b64decode(config['module'])==Path('layout.wasm').read_bytes()
for name,key in [('Prompts','blank'),('Pipeline','example')]:
    assert Path('../copy/'+name+'.txt').read_bytes()==config[key].encode()
print('Proof.html',sha(page.encode()))
print('Copy1361.ttf',sha(font))
print('layout.wasm',sha(Path('layout.wasm').read_bytes()))
assert json.loads(Path('evidence/control.json').read_text())['scripts_identical']
print('Engine,version,keys,median_ms,p95_ms,max_ms,at_least_20ms,pipeline_ms,replay_ms')
hashes=set()
for engine in ('chromium','firefox','webkit'):
    d=Path('evidence')/engine
    write,read,audit,demo=[json.loads((d/(k+'.json')).read_text()) for k in ('write','read','audit','demo')]
    assert (d/'Pipeline.txt').read_bytes()==config['example'].encode()
    assert audit['big']['bytes']==8192 and audit['result']['bytes']==3584
    hashes.add((audit['big']['sha256'],audit['result']['sha256'],sha((d/'Continued.txt').read_bytes())))
    t=write['typing']
    assert len(write['keys'])==t['n']==1373 and len(write['submissions'])==29
    ms=dict(write['submissions'])['cat big | lower | grep hello > result']
    print(engine,write['version'],t['n'],round(t['median'],2),round(t['p95'],2),round(t['max'],2),t['at_least_20'],round(ms,2),read['open_ms'],sep=',')
assert len(hashes)==1
for k,v in zip(('big','result','Continued.txt'),hashes.pop()):print(k,v)
