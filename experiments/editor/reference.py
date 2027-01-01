"""Generate comparison data using the v1.0 axis path, outside the editor."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from terminal.terminal import Session,PATTERNS
from catalog import commands

out={}
with Session() as face:
    for _,cmd in commands():
        if cmd in out:continue
        lit=face.draw(cmd)[1]
        assert not any(lit[32*35:]),cmd
        result=''.join(PATTERNS[tuple(lit[i:i+35])] for i in range(0,32*35,35)).rstrip()
        assert not result.startswith(('ERR','FAULT','LIMIT')), (cmd,result)
        assert result or cmd=='ls',cmd
        if cmd.startswith('run calc '):
            a,op,b=cmd.split()[-1]
            assert result==str(int(a)+(1 if op=='+' else -1)*int(b))
        out[cmd]=result
Path(__file__).with_name('expected.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS',len(out),'v1.0 renders including independent arithmetic check')
