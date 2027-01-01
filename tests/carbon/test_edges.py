"""Independent regressions for unterminated lines, rollback and disk pressure."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from test_filesystem import check,results,here
from fixture import pipeline
import json
# A final LF fits at 8,191 bytes, overflows at 8,192.
check('unterminated input',[
    ('echo HeLLo > src',[]),('truncate src 5',[]),('truncate big 8186',[]),('append src big',[]),
    (pipeline,[]),('status',['0']),('stat result',['result 8192 43']),
    ('truncate big 8192',[]),(pipeline,['REDIR FULL']),('status',['1']),('stat result',['result 0 0']),('fsck',['OK'])])
# 43 + 40 + 40 + 5*43 + 14 = 352. The 40-block destination must survive.
setup=[('truncate big 8192',[]),('echo keep > result',[]),('truncate result 7680',[]),('cp result saved',[])]
setup += [('cp big '+name,[]) for name in 'abcde']
setup += [('truncate x 2688',[])]
check('large file rollback',setup+[
    ('df',['TOTAL USED FREE','67584 67584 0']),('cat big | lower > result',['DISK FULL']),
    ('status',['1']),('cmp saved result',['SAME']),('fsck',['OK']),
    ('rm x',[]),('cat big | lower > result',[]),('cmp result big',['SAME']),('fsck',['OK'])])
(output_dir('carbon','native')/'edges.json').write_text(json.dumps(results,indent=2)+'\n')
