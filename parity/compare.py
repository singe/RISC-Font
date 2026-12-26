"""Compare only the original benchmark's 100 distinct observations."""
import csv
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parent
for name in ['cases.json','stress.py']:
    assert (root/name).read_bytes()==(root.parent/'dejavu'/name).read_bytes()
def load(path):
    with path.open() as f:
        return [r for r in csv.DictReader(f) if r['phase'] not in ('repeat','scroll')]
for seed in range(4):
    file='order-%d.csv'%seed if seed else 'fixed.csv'
    old=load(root.parent/'dejavu/evidence'/('dejavu.csv' if not seed else file))
    new=load(root/'evidence'/file)
    assert len(old)==len(new)==100
    for a,b in zip(old,new):
        assert all(a[k]==b[k] for k in ('command','id','phase','expected'))
    counts=Counter(r['status'] for r in new)
    print(file, 'correct',sum(r['status'] in ('match','miss') for r in old),'->',
          counts['match']+counts['miss'],dict(counts))
