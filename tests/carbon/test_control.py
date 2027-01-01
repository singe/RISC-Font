"""Run the identical paragraph through both release fonts and compare their outlines."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import subprocess,json,sys
from capacity import pressure
from pathlib import Path
here=CARBON
def check(directory,font):
    raw=subprocess.check_output([sys.executable,'-c',"""
import sys
from native import Session,parts,run,display,here,json
commands=json.loads(sys.argv[2])
groups,screen=parts(commands)
with Session(here/sys.argv[1]) as s:
    for group in groups:assert run(s,group)
    print(json.dumps(display(s,screen)[:10]))
""",font,json.dumps([c for c,_ in pressure()[:18]])],cwd=directory)
    return json.loads(raw)
old=check(TESTS/'carbon/fixtures/pipe-full','Stream120.ttf')
new=check(TESTS/'carbon','Carbon136.ttf')
assert old[:4]==['$ status','1','$ cat f | grep V | cat','PIPE FULL'],old
assert new[:9]==['$ status','0','$ cat f | grep V | cat',*pressure()[16][1]],new
(output_dir('carbon','native')/'control.json').write_text(json.dumps({'v1.20':old,'v1.36':new},indent=2)+'\n')
print('PASS same commands, v1.20 PIPE FULL, v1.36 six rows and status zero')
