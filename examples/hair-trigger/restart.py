"""One real process per 1,000 ordinary key events, including the first."""
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from carbon.run_results import output_dir
from tests.journal.renderers import blank,dialogue,drive
from tests.carbon.capacity import wrap
from font.layout import ORDINARY,slots,STOP
from font.guide import VERSION

engine,phase=sys.argv[1:]
index=int(phase)
out=output_dir('hair-trigger',engine)/engine
out.mkdir(exist_ok=True)
source=out/f'{index-1}.txt' if index%2 else blank
target=out/f'{index}.txt'
report={'commands':[],'reopen':source!=blank}
lengths=[28,29,30,34,57,58,59,86,87,88,116,117,128]


def run(screen,paste,save,type_command):
    send=dialogue(screen,type_command,report,'$')
    def issue(s,*rows):
        report['commands'].append(s)
        send(s,*rows)
    def echo(n,i):
        # Reproducible mixed-case text. Rotate both lengths and content.
        alphabet='AbC0123456789-Zyx_WvUtSrQpOnMlKjIhGfEd'
        start=(i+index*7)%len(alphabet)
        text=(alphabet*6)[start:start+n-5]
        issue('echo '+text,*wrap(text))
    def file(i):return 'Hair'+str(i)
    if index%2:issue('cat f',file(index-1))
    issue('uname -r',VERSION)
    issue('echo '+file(index)+' > f')
    issue('cat f | lower',file(index).lower())
    for i,n in enumerate(lengths[index:]+lengths[:index]):echo(n,i)
    echo(1000-sum(map(len,report['commands']))-len('fsck'),len(lengths))
    issue('fsck','OK')
    save(target)
    body=''.join(cmd+';' for cmd in report['commands'])
    assert target.read_text()==source.read_text().replace(STOP,body+STOP)
    assert slots(target.read_text()[1:].split(STOP)[0])<=ORDINARY
    assert sum(map(len,report['commands']))==len(report['keys_ms'])==1000

drive(engine,'hair-trigger',phase,source,target,run,report)
