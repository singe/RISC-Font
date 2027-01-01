"""Check block accounting after a multi-block transfer and replacement."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
q.app.clipboard().setText((here/'relay.txt').read_text())
q.w.paste()
q.app.processEvents()
q.verify(['$','$ chmod +x relay'])
for cmd in ['rm pkg.b64','mkdir data','mkdir tmp','echo 0123456789 > /data/big','truncate /data/big 1524']:
    q.command(cmd)
q.command('./relay big',['/tmp/big bytes 1524'])
q.command('cmp /data/big /tmp/big',['SAME'])
q.command('stat /tmp/big',['big 1524 8'])
q.command('echo short > /data/big')
q.command('./relay big',['/tmp/big bytes 6'])
q.command('stat /tmp/big',['big 6 1'])
q.command('fsck',['OK'])
print('PASS descriptor copy, compare, truncate and fsck')
