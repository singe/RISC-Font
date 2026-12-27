"""Validate the captured trials and report first-pass and retry results separately."""
import csv
from pathlib import Path
base=Path(__file__).resolve().parent
def results(name):
    with (base/'evidence'/name).open() as f:
        return list(csv.reader(f))[1:]
for name in ['stress.py','cases.json']:
    assert (base/name).read_bytes()==(base.parent/'parity'/name).read_bytes()
for name in ['fixed','order-1','order-2','order-3']:
    rows=[r for r in results(name+'.csv') if r[0] not in ('scroll','repeat')]
    assert len(rows)==len({r[7] for r in rows})==100
    assert all(r[5] in ('match','miss','rejected') for r in rows)
    print(name,sum(r[5]!='rejected' for r in rows))
pairs=results('pairs.csv')
assert len(pairs)==100
for a,b,g1,o1,d1,g2,o2,d2,g3,o3,d3 in pairs:
    assert a!=b and g1==g2!=g3 and o1==a.upper()==o2 and o3==b.upper()
    assert d1==d3=='0' and int(d2)>0
print('Isolated collisions flagged and recovered',len(pairs))
warm=results('warm.csv')
assert [r[0] for r in warm]==[s for pair in pairs for s in pair[:2]]
for i in (1,3):
    assert all((r[i]==r[0].upper())==(r[i+1]=='0') for r in warm)
    print('Warm correct',sum(r[i]==r[0].upper() for r in warm),'diagnostics',sum(r[i]=='[STALE]' for r in warm))
