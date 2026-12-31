from repo_paths import CARBON, TESTS
from support import *
from PyQt5.QtGui import QTextLayout
w=editor(QFont.PreferNoHinting)
for s in sys.argv[1:]:
 l=QTextLayout(s,w.font());l.beginLayout();l.createLine().setLineWidth(150000);l.endLayout()
 ids=[i for r in l.glyphRuns() for i in r.glyphIndexes()]
 print(ids)
