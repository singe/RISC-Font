"""Compare the release font's visible output and real pipe drain counts with GNU references."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from capacity import volume,wrap
from native import Session,here,parts,run,outline,display,H,EXTRA
import os,subprocess,json
checks=[]
def reference(cmd,src):
    data=src
    for stage in cmd.split('|')[1:]:
        p=subprocess.run(stage.split(),input=data,capture_output=True,env=dict(os.environ,LC_ALL='C'))
        assert p.returncode in (0,1) and not p.stderr
        data=p.stdout
    return data
def rows(data):
    out=[]
    for b in data.splitlines(keepends=True):
        text=b.removesuffix(b'\n').decode('ascii')
        out.extend(wrap(text))
        if b.endswith(b'\n') and len(text)%32==0:out.append('')
    while out and not out[-1]:out.pop()
    return out
def exercise(writes,src,commands):
    batch=writes+commands
    groups,screen=parts(batch)
    expected=[]
    with Session(here/'Carbon136.ttf') as s:
        for i,(cmd,ids) in enumerate(zip(batch,groups,strict=True)):
            assert run(s,ids),cmd
            o=outline(s,ids[-1:])
            slices,drains=(o.points[k].y for k in (1,2))
            assert 1<=slices<=EXTRA+1
            if i<len(writes):
                assert drains==0
                continue
            result=reference(cmd,src)
            assert drains==len(result)//128,(cmd,len(result),drains)
            want=rows(result)
            assert len(want)<=48
            expected[:0]=wrap('$ '+cmd)+want
            got=display(s,screen)
            assert got[:min(H,len(expected))]==expected[:H],(cmd,got[:7],expected[:7])
            checks.append(dict(command=cmd,input_bytes=len(src),gnu_bytes=len(result),
                               rows=len(want),slices=slices,drains=drains,tail=len(result)%128))
            print(checks[-1],flush=True)
        before=display(s,screen)
        for ids in reversed(groups):assert run(s,ids)
        assert display(s,screen)==before
writes,_=volume()
src=b''.join((c[5:-5]+'\n').encode() for c in writes)
assert len(src)==1524
exercise(writes,src,['cat f | grep V | cat','cat f | grep -v xyz | cat','cat f|grep 47|cat',
    'cat f|grep xyz|cat','cat f|grep -v V|cat','cat f|grep -o V|cat','cat f|sed s/V/Z/g|cat',
    'cat f|head -n 8|cat','cat f|cat','cat f | grep V | cat'])
# Cross EOF, newline and exact-full boundaries with a different input.
for n in (127,128,129,255,256,257):
    lengths=[73]*(n//73)+[n%73]
    lines=[chr(75+i)*(size-1) for i,size in enumerate(lengths)]
    writes=['echo '+line+' >> f' for line in lines]
    src=('\n'.join(lines)+'\n').encode()
    assert len(src)==n
    exercise(writes,src,['cat f | cat','cat f | grep -v zz | cat'])
(output_dir('carbon','native')/'pressure.json').write_text(json.dumps(checks,indent=2)+'\n')
print('PASS',len(checks),'GNU output and drain comparisons with replay')
