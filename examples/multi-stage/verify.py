"""Check the uploaded images, both transcripts, byte audits and key samples."""
import hashlib,json,math,statistics,sys
from workload import root,body,pipeline,data,result,run
sys.path.insert(0,str(root/'examples/executables'))
from encode import encode
for image in (root/'examples/pipeline-stage/lower',root/'examples/pipeline-stage/tag',root/'examples/multi-stage/grep',root/'examples/multi-stage/mark'):
    program=image.name
    assert encode(image.with_suffix('.rfx').read_bytes(),program)==image.with_suffix('.txt').read_text()
sys.path.insert(0,str(root/'carbon'))
from run_results import reports, saved_sheet
ev=reports('multi-stage',root/'examples/multi-stage/evidence')
repeated=body+'truncate /tmp/result 7;stat /tmp/result;'+';'.join(run)+';'
for name,commands in [('Pipeline.txt',body),('Repeated.txt',repeated)]:
    expected=(root/'copy/Prompts.txt').read_text().replace(chr(0xe001),commands+chr(0xe001))
    for engine in ['qt','chromium']:
        assert saved_sheet(ev,engine,name).read_bytes()==expected.encode()
for engine in ['qt','chromium']:
    times=[]
    pipe=[]
    for stage in ['write','read','data','tmp','repeat']:
        report=json.loads((ev/engine/(stage+'.json')).read_text())
        if stage in ('data','tmp','repeat'):
            expected=data if stage=='data' else result
            assert report['bytes']==len(expected)
            assert report['sha256']==hashlib.sha256(expected).hexdigest()
        else:
            assert len(report['pipeline_keys'])==len(pipeline)
            pipe+=report['pipeline_keys']
        times+=report['keys_ms']
    for label,keys in [('pipeline',pipe),('all',times)]:
        keys.sort()
        p95=keys[math.ceil(.95*len(keys))-1]
        print(engine,label,len(keys),'keys, median',round(statistics.median(keys),3),'p95',p95,
              'max',max(keys),'ms, at least 20 ms',sum(t>=20 for t in keys))
        assert p95<20
