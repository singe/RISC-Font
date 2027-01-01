"""Directory and lookup tests using rendered rows from a fresh stock Qt widget."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests.journal import test_restart as qt

qt.load(qt.here/'Prompts.txt')
def check(commands,*rows):
    qt.app.clipboard().setText(commands)
    qt.w.paste()
    qt.app.processEvents()
    qt.verify(['$',*rows])
    print('PASS',commands,flush=True)

check('mkdir bin;mkdir lib;mkdir lib/sub;cd lib/sub;pwd;','$ pwd','/lib/sub')
check('echo inner > note;cd /;echo outer > note;cat lib/sub/note;','$ cat lib/sub/note','inner')
check('cat note;','$ cat note','outer')
check('echo test > lib/test;cat /lib/test;','$ cat /lib/test','test')
check('mv lib renamed;cd renamed/sub;cat ../test;','$ cat ../test','test')
check('pwd;','$ pwd','/renamed/sub')
check('cd /;mv renamed renamed/sub;status;','$ status','1')
check('rmdir renamed;','$ rmdir renamed','Directory not empty')
check('mkdir bin;','$ mkdir bin','File exists')
check('echo #!/bin/sh > bin/test;echo echo first >> bin/test;chmod +x bin/test;ls -l bin;',
      '$ ls -l bin','-rwx test 21 1')
check('echo #!/bin/sh > renamed/test;echo echo last >> renamed/test;chmod +x renamed/test;/renamed/test;',
      '$ /renamed/test','last')
# Use a non-builtin name for PATH lookup. The resident test command has priority.
check('mv bin/test bin/show;mv renamed/test renamed/show;export PATH=/bin:/renamed;show;','$ show','first')
check('export PATH=/missing:/renamed:/bin;show;','$ show','last')
check('chmod -x renamed/show;show;','$ show','first')
check('chmod -x bin/show;show;status;','$ status','126')
check('chmod +x bin/show;cd bin;export PATH=.;show;','$ show','first')
check('cd /;export PATH=/late;mkdir late;cp bin/show late;show;','$ show','first')
check('rm late/show;rmdir late;export PATH=;show;status;','$ status','127')
check('fsck;','$ fsck','OK')
