"""Run actual Qt-shaped command glyphs. Compare physical files with Unix."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import subprocess,os,json,hashlib
from test_filesystem import check,results,here
from fixture import fixture,pipeline
evidence=output_dir('carbon','native')
def reference(src):
    env=dict(os.environ,LC_ALL='C')
    data=subprocess.check_output(['tr','A-Z','a-z'],input=src,env=env)
    return subprocess.check_output(['grep','-aF','hello'],input=data,env=env)
setup,data=fixture()
want=reference(data)
assert len(data)==8192 and len(want)==3584
jobs=[(c,[]) for c in setup]+[('stat big',['big 8192 43']),(pipeline,[]),('status',['0']),('stat result',['result 3584 19']),('fsck',['OK'])]
check('8 KiB split matches',jobs,dict(src=data[:1024],big=data,result=want))
results[-1].update(input_bytes=len(data),output_bytes=len(want),lines=want.count(b'\n'),output_sha256=hashlib.sha256(want).hexdigest())
(evidence/'input.bin').write_bytes(data)
(evidence/'unix-reference.bin').write_bytes(want)
# Include the last byte of a single full-size line. GNU grep -a treats NUL as data.
long=bytes(8186)+b'HeLLo\n'
check('8192-byte line',[('echo HeLLo > src',[]),('truncate big 8186',[]),('append src big',[]),(pipeline,[]),('status',['0']),('stat result',['result 8192 43']),('fsck',['OK'])],dict(src=b'HeLLo\n',big=long,result=reference(long)))
check('bounds and failure',[
    ('echo HeLLo > src',[]),('truncate big 1518',[]),('append src big',[]),(pipeline,[]),('stat result',['result 1524 8']),
    ('truncate big 1519',[]),('append src big',[]),(pipeline,[]),('stat result',['result 1525 8']),
    ('truncate big 8192',[]),('cat big | lower | grep missing > result',[]),('status',['1']),('stat result',['result 0 0']),
    ('cat big | lower > big',['REDIR ERR']),('stat big',['big 8192 43']),('fsck',['OK'])])
(evidence/'division.json').write_text(json.dumps(results,indent=2)+'\n')
