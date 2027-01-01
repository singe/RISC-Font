"""All 12 x 12 ordered pairs, same full 1,524-byte input, default counts."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import json
from concurrent.futures import ProcessPoolExecutor
from test_pairs import ops,reference
from test_redirect import batch,source,here
commands=tuple(x.split(' -n')[0] for x in ops)
def test_op(a):
    inputs=reference(a,source)[0]
    cases=[]
    for b in commands:
        out,rc=reference(b,inputs)
        cases.append((f'{a} f | {b} > g',out,rc,[]))
    return batch(cases)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        results=[record for group in pool.map(test_op,commands) for record in group]
    assert len(results)==144
    (output_dir('carbon','native')/'full-pairs.json').write_text(json.dumps(results,indent=2)+'\n')
    print('PASS',len(results),'full-file pairs')
