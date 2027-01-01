"""Compare identical file workloads while keeping the primary run intact."""
from repo_paths import CARBON, TESTS
import csv, math
from statistics import median
from pathlib import Path
from carbon.run_results import selected
root=selected('carbon')
table=['| File workload | Median typing ms | p95 ms | Median submit ms |','|---|---:|---:|---:|']
runs=[]
for suffix in ('','-2','-3'):
    path=root/f'cut{suffix}-keys.csv'
    with path.open() as f:
        rows=list(csv.DictReader(f))
    keys=[(r['command'],r['column'],r['key']) for r in rows]
    if runs:assert keys==reference
    else:reference=keys
    def timings(commit):
        return sorted(int(r['ns'])/1e6 for r in rows if (r['key']==';')==commit)
    draft,submit=timings(False),timings(True)
    assert (len(draft),len(submit))==(1919,28)
    runs.append(median(draft))
    table.append(f'| {path.name} | {runs[-1]:.3f} | {draft[math.ceil(.95*len(draft))-1]:.3f} | {median(submit):.3f} |')
table+=['',f'Median of the three typing medians was {median(runs):.3f} ms. The demo shows all three medians. The paired report uses the first run.']
print('\n'.join(table))
(root/'repeat.md').write_text('\n'.join(table)+'\n')
