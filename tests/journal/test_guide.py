"""Check the new commands from Qt pixels with no shell-aware editor."""
from repo_paths import COPY
# Reuse the restart harness's stock QPlainTextEdit and pixel decoder.
import test_restart as qt
import sys
sys.path.insert(0,str(COPY))
import guide
qt.load(qt.here/'Prompts.txt')
qt.command('uname',['RISC Font'])
qt.command('uname -a',['RISC Font 1.45 rv32i','Kindling'])
qt.command('commands',guide.INDEX)
qt.command('grep -h',['Usage: grep [-ivcno] TEXT [FILE]'])
qt.command('run fib -h',['Usage: run fib N'])
qt.command('load args',['LOADED'])
qt.command('programs',['fib wc calc cp args','','[Above: ROM + loaded images]',*guide.INDEX])
qt.command('echo safe > a')
qt.command('rm -h',['Usage: rm FILE'])
qt.command('cat a',['safe'])
qt.command('fsck',['OK'])
print('Qt guide passed')
