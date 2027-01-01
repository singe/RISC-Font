"""Cross-process acceptance. Only the UTF-8 document travels to the new face."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import os,sys,subprocess,hashlib,json,time
from paper import *
from capacity import cabinet
from fixture import fixture,pipeline
from test_filesystem import check,results
out=output_dir('carbon','native')
def case(name):
    if name=='full':
        jobs,names,data=cabinet()
        return [c for c,_ in jobs[:44]],dict.fromkeys(names,data),[('df',['TOTAL USED FREE','67584 67584 0']),('cmp a x29',['SAME'])]
    if name=='fragmented':
        commands,data=fixture()
        lower=subprocess.check_output(['tr','A-Z','a-z'],input=data,env={'LC_ALL':'C'})
        match=subprocess.check_output(['grep','hello'],input=lower)
        # Create a hole before the first append, then reuse the freed blocks.
        setup=['truncate gap 768','touch A','echo keep > a']+commands[:17]+['rm gap']+commands[17:]+[pipeline,'echo discarded > old','rm old','truncate zeros 193']
        return setup,dict(A=b'',a=b'keep\n',src=data[:1024],big=data,result=match,zeros=bytes(193)),[('stat big',['big 8192 43']),('stat result',['result 3584 19']),('cat a',['keep']),('stat A',['A 0 0']),('stat old',['ERR'])]
    return [],{},[('df',['TOTAL USED FREE','67584 0 67584'])]
def run_case(name):
    setup,files,jobs=case(name)
    path=out/(name+'.rfcp.txt')
    if sys.argv[1]=='save':
        with Session(font) as s:
            if setup:execute(s,setup)
            t=time.monotonic();doc=save(s);elapsed=time.monotonic()-t
            assert save(s)==doc
            path.write_bytes(doc.encode())
            print('Saved',name,len(doc),'symbols, seconds',round(elapsed,3),flush=True)
        return
    doc=path.read_bytes().decode()
    t=time.monotonic()
    with restore(doc) as s:
        elapsed=time.monotonic()-t
        assert save(s)==doc
        after=['rm x29','cp a x29','cmp x29 a'] if name=='full' else ['echo updated > b','cat b']
        rows=execute(s,after+['fsck'])
        assert rows[1]=='OK' and rows[3]==('SAME' if name=='full' else 'updated'),rows[:8]
        changed=save(s)
    with restore(changed) as s:
        assert save(s)==changed
    check(name,jobs+[('fsck',['OK'])],files or False,doc)
    result=results[-1]
    result.update(logical_bytes=sum(map(len,files.values())),files=len(files),symbols=len(doc),utf8_bytes=len(doc.encode()),restore_s=round(elapsed,4),sha256_document=hashlib.sha256(doc.encode()).hexdigest(),resaved=True)
    print('PASS',result,flush=True)
    (out/(name+'.json')).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)==3:run_case(sys.argv[2])
    else:
        for name in ['empty','fragmented','full']:
            for mode in ['save','load']:
                subprocess.run([sys.executable,'-u',__file__,mode,name],check=True,env=dict(os.environ,RISC_RESULTS=str(out)))
