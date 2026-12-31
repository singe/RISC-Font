"""Disposable seven-page C traversal, with a visible result from every addition."""
from repo_paths import CARBON, TESTS
from run_results import output_dir
import json,os,shutil,subprocess,sys,tempfile
from native import here,parts,Session,run,display,outline
from paging_plan import plan
with tempfile.TemporaryDirectory(dir=here.parent) as d:
    from pathlib import Path
    tmp=Path(d)
    for glob in ('*.py','*.S','*.ld'):
        for p in here.glob(glob):shutil.copy(p,tmp)
    shutil.copytree(here/'tasks',tmp/'tasks')
    # The packed catalogue has a separate length ceiling. Swap out table
    # for this experiment and keep the release font untouched.
    for ext in ('bin','c'):(tmp/'tasks'/('table.'+ext)).unlink()
    count=411
    src=tmp/'tasks/steps.c'
    src.write_text('#include "filter.h"\nTASK(steps){INPUT; volatile unsigned total=size;\n'+
        ''.join('total+='+str(n)+';\n' for n in range(1,count+1))+
        'buf[0]=total&255;write(buf,1);return 0;}\n')
    subprocess.run([sys.executable,'-c',"from compile_tasks import *;p=Path('tasks/steps.c');p.with_suffix('.bin').write_bytes(compile_stage(p))"],cwd=tmp,check=True)
    size=(tmp/'tasks/steps.bin').stat().st_size
    assert 4800<size<=5120,size
    subprocess.run([sys.executable,'build.py'],cwd=tmp,check=True)
    app=json.loads((tmp/'banks.json').read_text())['steps']
    os.environ['COMMON_FONT']=str(tmp/'Carbon136.ttf')
    cmds=['write f a','steps f | xxd -p','steps f | xxd -p']
    groups,screen=parts(cmds)
    results=[]
    with Session(tmp/'Carbon136.ttf') as s:
        for cmd,ids in zip(cmds,groups,strict=True):
            assert run(s,ids),cmd
            if cmd.startswith('write'):continue
            pts=outline(s,ids[-1:]).points
            slices,faults,hits,evictions=[pts[i].y for i in (1,13,14,15)]
            rows=display(s,screen)
            assert rows[1]==f'{(1+sum(range(1,count+1)))%256:02x}',rows[:3]
            assert faults==app['pages']-1 and hits==0 and evictions>=4
            results.append(dict(slices=slices,faults=faults,hits=hits,evictions=evictions,output=rows[1]))
    (output_dir('carbon','native')/'stride.json').write_text(json.dumps(dict(image=app,runs=results),indent=2)+'\n')
    print('PASS seven-page traversal',app,results)
