"""Check binary identity, both saved documents and readback hashes."""
import hashlib,json,math,statistics,sys
from workload import root,body,install,binary,data
sys.path.insert(0,str(root/'examples/executables'))
from encode import encode
assert encode(binary,'relay')==install
sys.path.insert(0,str(root/'carbon'))
from run_results import reports, saved_sheet
ev=reports('stream-copy',root/'examples/stream-copy/evidence')
for name in ['Relay.txt','Repeated.txt']:
    assert saved_sheet(ev,'qt',name).read_bytes()==(ev/'chromium'/name).read_bytes()
assert saved_sheet(ev,'qt','Relay.txt').read_text()==(root/'copy/Prompts.txt').read_text().replace(chr(0xe001),body+chr(0xe001))
for engine in ['qt','chromium']:
    times=[]
    for stage in ['write','read','overwrite','data','tmp']:
        report=json.loads((ev/engine/(stage+'.json')).read_text())
        if stage in ('data','tmp'):
            assert report['bytes']==len(data)==8192
            assert report['sha256']==hashlib.sha256(data).hexdigest()
        else:
            assert len(report['relay_keys'])==len('./relay big')
        times+=report['keys_ms']
    times.sort()
    print(engine,len(times),'keys, median',statistics.median(times),'p95',times[math.ceil(.95*len(times))-1],
          'max',max(times),'ms, at least 20 ms',sum(t>=20 for t in times))
