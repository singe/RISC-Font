"""Check the new commands from Qt pixels with no shell-aware editor."""
# Reuse the restart harness's stock QPlainTextEdit and pixel decoder.
from repo_paths import ROOT
from tests.journal import test_restart as qt
from font import guide
qt.load(qt.here/'Prompts.txt')
qt.command('uname',['RISC Font'])
qt.command('uname -r',['1.48.1'])
qt.command('uname -a',['RISC Font 1.48.1 rv32i','Awaiting Input'])
qt.command('commands',guide.INDEX)
qt.command('grep -h',['Usage: grep [-ivcno] TEXT [FILE]'])
qt.command('run fib -h',['Usage: run fib N'])
qt.command('load args',['LOADED'])
qt.command('programs',['fib wc calc cp args','','[Above: ROM + loaded images]',*guide.INDEX])
qt.command('echo safe > a')
qt.command('rm -h',['Usage: rm FILE'])
qt.command('cat a',['safe'])
qt.command('fsck',['OK'])
qt.command('appendln /a first line')
qt.command('cat a',['safe','first line'])
qt.command('truncate a 8190')
qt.command('appendln a XX',['ERR'])
qt.command('stat a',['a 8190 43'])
qt.command('appendln a Z')
qt.command('dd a t 8190 2')
qt.command('cat t',['Z'])
qt.command('fsck',['OK'])
print('Qt guide passed')
