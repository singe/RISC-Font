"""Probe the real font at the all-distinct boundary, then exceed it by one word."""
import json,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
from native import Session,parts,display,run,here

base=json.loads((here/'pool.json').read_text())
def build(root,extra,shared=False):
    task=root/'tasks/upper.bin'
    # ADDI t6,t6,imm. Each word is new. t6 is caller-saved and dead on entry.
    # Fall through into the separately compiled upper routine after all words.
    count=extra//4
    assert extra%4==0 and count<=4096
    prefix=b''.join(struct.pack('<I',((2048+(0 if shared else i))%4096)<<20|31<<15|31<<7|19) for i in range(count))
    task.write_bytes(prefix+(here/'tasks/upper.bin').read_bytes())
    return subprocess.run([sys.executable,'build.py'],cwd=root,stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT,text=True)

def verify(root):
    commands=['echo Abc XYz > f','upper f','pump f | upper | tally','cat f','status']
    groups,screen=parts(commands)
    expected=['$ status','0','$ cat f','Abc XYz','$ pump f | upper | tally',
              '8 '+str(sum(b'ABC XYZ\n')),'$ upper f','ABC XYZ','$ echo Abc XYz > f']
    with Session(root/'Grow125.ttf') as s:
        for ids in groups:assert run(s,ids)
        assert display(s,screen)[:len(expected)]==expected
        for ids in reversed(groups):assert run(s,ids)
        assert display(s,screen)[:len(expected)]==expected
    return expected

with tempfile.TemporaryDirectory(dir=here.parent) as d:
    root=Path(d)
    for pattern in ('*.py','*.S'):
        for f in here.glob(pattern):shutil.copy(f,root/f.name)
    shutil.copytree(here/'tasks',root/'tasks')
    extra=base['additional_unique_bytes']
    rejected=build(root,extra+4)
    assert rejected.returncode and 'ValueError: decoded ROM pool full' in rejected.stdout,rejected.stdout
    print('PASS rejected',extra+4,flush=True)
    for label,n in [('unique',extra),('shared',base['address_headroom'])]:
        result=build(root,n,label=="shared")
        assert not result.returncode,result.stdout
        stats=json.loads((root/'pool.json').read_text())
        assert stats['distinct']==base['distinct']+(n//4 if label=='unique' else 1)
        assert stats['rom_bytes']==base['rom_bytes']+n
        assert stats['additional_unique_bytes']==0
        visible=verify(root)
        print('PASS',label,n,stats['rom_bytes'],visible,flush=True)
        (here/'evidence'/('pool-'+label+'.json')).write_text(json.dumps(dict(
          stats=stats,extra_bytes=n,rendered=visible,rejected_unique_bytes=extra+4),indent=2)+'\n')
