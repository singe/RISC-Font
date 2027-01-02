"""Release integrity checks and human-readable figures from recorded runs."""
import sys,json,base64,hashlib,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'../carbon')
from run_results import reports
data=reports('neon',Path('evidence'))
sha=lambda b:hashlib.sha256(b).hexdigest()
page=Path('Carbon-Copy-Neon.html').read_text()
assert 'href="https://singe.github.io/RISC-Font/docs/"' in page
config=json.loads(page.split('<script type="application/json" id="assets">')[1].split('</script>')[0])
font=base64.b64decode(config['font'])
assert font==Path('../copy/RISCFont-v1.51.ttf').read_bytes()
assert sha(font)=='7be4954dfc2349ec17e33ba1651e5af71644b7497ecf188f70622d35e72c7fbf'
assert base64.b64decode(config['module'])==Path('../layout/layout.wasm').read_bytes()
assert next(d['text'] for d in config['demos'] if d['name']=='Hair Trigger')==Path('../examples/hair-trigger/Typing.txt').read_text()
assert next(d['text'] for d in config['demos'] if d['name']=='Scriptorium')==Path('../examples/scriptorium/Scriptorium.txt').read_text()
for name,key in [('Prompts','blank'),('Pipeline','example')]:
    assert Path('../copy/'+name+'.txt').read_bytes()==config[key].encode()
assert next(d["text"] for d in config["demos"] if d["name"]=="Compile C")==Path("../examples/compiler/fixtures/Compiler.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="Two C stages")==Path("../examples/multi-stage/fixtures/Pipeline.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="C pipeline stage")==Path("../examples/pipeline-stage/fixtures/Pipeline.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="8 KiB C copy")==Path("../examples/stream-copy/fixtures/Relay.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="Carbon Bridge")==Path("../examples/bridge/fixtures/Bridge.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="Kindling")==Path("../examples/kindling/Kindling.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="Fine Editor")==Path("../examples/fine/Fine.txt").read_text()
assert next(d["text"] for d in config["demos"] if d["name"]=="Awaiting Input")==Path("../examples/input/Awaiting.txt").read_text()
print('Carbon-Copy-Neon.html',sha(page.encode()))
print('RISCFont-v1.51.ttf',sha(font))
print('layout.wasm',sha(Path('../layout/layout.wasm').read_bytes()))
assert json.loads((data/'control.json').read_text())['scripts_identical']
print('Measurements from',data)
print('Engine,version,keys,median_ms,p95_ms,max_ms,at_least_20ms,pipeline_ms,replay_ms')
hashes=set()
for engine in ('chromium','firefox','webkit'):
    d=data/engine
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
assert len({sha(p.read_bytes()) for p in data.glob('*-ui.json')})==1
assert len(list(data.glob('*-ui.json')))==3
bank=json.loads((data/'catalog.json').read_text())
assert set(bank)=={s for items in config['catalog'].values() for s,_ in items}
assert not any('ERR' in rows or '!!' in rows for rows in bank.values())
print('Reference entries tested in Chromium',len(bank))
