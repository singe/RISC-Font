"""A separately compiled guest checks seek, EOF and window rebinding."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
q.app.clipboard().setText((here/'edges.txt').read_text())
q.w.paste()
q.app.processEvents()
q.verify(['$','$ chmod +x edges'])
for cmd in ['rm pkg.b64','mkdir data','mkdir tmp','echo S > /data/big',
            'truncate /data/big 8192','cp /data/big /tmp/big']:
    q.command(cmd)
q.command('./edges',['Edges OK'])
q.command('status',['0'])
q.command('stat /tmp/big',['big 8192 43'])
q.command('fsck',['OK'])
print('PASS three descriptors, offset 1524, seek, EOF, write limit and fsck')
