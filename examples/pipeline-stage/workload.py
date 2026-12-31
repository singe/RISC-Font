"""Two independent 8 KiB workloads with 3,584 bytes of matches."""
import sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'carbon'),str(root)]
from tests.carbon.crossroads_fixture import fixture
from tests.carbon.capacity import wrap
suite=os.environ.get('SPLICE_SUITE','evidence')
assert suite in ('evidence','crossroads')
if suite=='crossroads':
    setup,data=fixture()
else:
    # Keep the editable document short. The first match straddles byte 64.
    lines=['AbCd'*15+'XYHeLLo'+'T'*12,'other'+'Y'*42,
           'HeLLo'+'Z'*26,'Q'*30+'WoRLd'+'R'*60]
    data=(('\n'.join(lines)+'\n')*32).encode()
    setup=['rm pkg.b64','mkdir data','mkdir tmp']
    setup+=['echo '+s+(' >> s' if i else ' > s') for i,s in enumerate(lines)]
    setup+=['cp s t','append t s']*2+['cp s /data/big']+['append s /data/big']*7
result=b''.join(line for line in data.lower().splitlines(True) if b'hello' in line)
assert (len(data),len(result))==(8192,3584)
install=(root/'examples/pipeline-stage/lower.txt').read_text()+';'.join(setup)+';'
pipeline='cat /data/big | ./lower | grep hello > /tmp/result'
run=[pipeline,'status','stat /tmp/result','fsck']
head=['$ fsck','OK','$ stat /tmp/result','result 3584 19','$ status','0',*wrap('$ '+pipeline)]
body=install+'stat /data/big;'+';'.join(run)+';'
assert sum((len(c)+28)//29 for c in body.split(';'))+16<=101
