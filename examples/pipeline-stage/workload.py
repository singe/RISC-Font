"""Two independent 8 KiB workloads with 3,584 bytes of matches."""
import sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from font.layout import ORDINARY, slots
from tests.carbon.crossroads_fixture import fixture
from tests.carbon.capacity import wrap
suite=os.environ.get('SPLICE_SUITE','evidence')
assert suite in ('evidence','crossroads')
if suite=='crossroads':
    setup,data=fixture()
else:
    from tests.carbon.mixed import data,setup
result=b''.join(line for line in data.lower().splitlines(True) if b'hello' in line)
assert (len(data),len(result))==(8192,3584)
install=(root/'examples/pipeline-stage/lower.txt').read_text()+';'.join(setup)+';'
pipeline='cat /data/big | ./lower | grep hello > /tmp/result'
run=[pipeline,'status','stat /tmp/result','fsck']
head=['$ fsck','OK','$ stat /tmp/result','result 3584 19','$ status','0',*wrap('$ '+pipeline)]
body=install+'stat /data/big;'+';'.join(run)+';'
assert slots(body)+16<=ORDINARY
