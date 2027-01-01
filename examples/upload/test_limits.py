"""Exercise transfer limits and preservation of an installed app via Qt pixels."""
import sys,struct
from pathlib import Path
from encode import encode
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from tests.journal import test_restart as q

def paste(line,expected):
    q.app.clipboard().setText(line)
    q.w.paste()
    q.app.processEvents()
    q.verify(['$','$ '+line.split(';')[-2],expected])

q.load(q.here/'Prompts.txt')
raw=(here/'vowels.rfx').read_bytes()
if sys.argv[1:] == ['max']:
    padded=raw[:4]+struct.pack('<I',1024)+raw[8:].ljust(1032,b'\0')
    paste(encode('full',padded),'LOADED')
    q.command('full alphabet',['Vowels: 3'])
else:
    line=encode('vowels',raw)
    assert line==(here/'Paste.txt').read_text()
    paste(line,'LOADED')
    paste(line.replace('5246','5247',1),'UPLOAD ERROR')
    q.command('status',['2'])
    q.command('vowels alphabet',['Vowels: 3'])
    q.command('install badname8',['UPLOAD ERROR'])
    q.command('data ab',['UPLOAD ERROR'])
    q.command('install test',['READY'])
    q.command('data 0x',['UPLOAD ERROR'])
    q.command('install test',['READY'])
    q.command('data abc',['UPLOAD ERROR'])
    q.command('install test',['READY'])
    q.command('abort',['ABORTED'])
    q.command('commit 0000',['UPLOAD ERROR'])
    q.command('vowels why',['Vowels: 0'])
q.command('fsck',['OK'])
print('PASS')
