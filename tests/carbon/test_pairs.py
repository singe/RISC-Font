"""Exercise every ordered pair with redirection, compact wc and last-stage status."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from functools import lru_cache
import subprocess,os
from native import *
from capacity import wrap
ops=('pump','lower','upper','tally','cat','grep h','wc','rev','tac','tr h z','head -n 1','tail -n 1')
@lru_cache(None)
def reference(op,data):
    if op=='tally':return f'{len(data)} {sum(data)}\n'.encode(),0
    cmd=dict(pump='cat',lower='tr A-Z a-z',upper='tr a-z A-Z').get(op,op)
    r=subprocess.run(cmd.split(),input=data,stdout=subprocess.PIPE,env=dict(os.environ,LC_ALL='C'))
    assert r.returncode==0 or (cmd=='grep h' and r.returncode==1)
    out=b' '.join(r.stdout.split())+b'\n' if cmd=='wc' else r.stdout
    return out,r.returncode
if __name__=="__main__":
    checks=[]
    for a in ops:
        batch=[('echo hEllo > f',[]),('echo Two >> f',[])]
        for b in ops:
            out,rc=reference(b,reference(a,b'hEllo\nTwo\n')[0])
            cmd=f'{a} f | {b} > g'
            checks.append(dict(command=cmd,output=out.decode(),status=rc))
            batch.extend([(cmd,[]),('status',[str(rc)]),('cat g',out.decode().splitlines())])
        groups,screen=parts([cmd for cmd,_ in batch])
        expected=[]
        with Session(here/'Carbon136.ttf') as s:
            for (cmd,rows),ids in zip(batch,groups,strict=True):
                assert run(s,ids),cmd
                expected[:0]=wrap('$ '+cmd)+rows
            assert len(expected)<=H
            for again in (False,True):
                if again:
                    for ids in reversed(groups):assert run(s,ids)
                for i,actual in enumerate(display(s,screen)[:len(expected)]):
                    assert actual==expected[i],(a,i,actual,expected[i],expected[max(0,i-3):i+5])
        print('PASS',a,len(ops),flush=True)
    assert len(checks)==144
    (output_dir('carbon','native')/'pairs.json').write_text(json.dumps(checks,indent=2)+'\n')
