"""Use the existing independent FreeType disk probe on the transferred sheet."""
import json, os, sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root/'tests/carbon'),str(root)]
os.environ.update(COMMON_FONT=str(root/'copy/RISCFont-v1.50.1.ttf'), TEST_FAMILY='RISC Font')
from test_filesystem import check, results
from capacity import cabinet
from font.layout import PREFIX, STOP, markers, W

image = Path(sys.argv[1])
text = image.read_text()
assert text.startswith(PREFIX) and text.endswith(STOP+markers)
body = text[len(PREFIX):text.index(STOP)]
assert body.endswith('restore;')
commands = body.split(';')[:-2]
assert all(cmd.startswith('~') and len(cmd)==W for cmd in commands)
jobs = [(cmd,['DATA']) for cmd in commands]+[('restore',['RESTORED']),('fsck',['OK'])]
_,names,content=cabinet()
check('restored nonzero volume',jobs,dict.fromkeys(names,content))
(image.parent/'physical.json').write_text(json.dumps(results,indent=2)+'\n')
