from qt_test_support import *
w=editor(QFont.PreferFullHinting)
for line in sys.argv[1:]:
 w.clear();QTest.keyClicks(w,line)
 dots=pixels(w)
 print(line,repr(''.join(next((chr(c) for c in range(32,127) if rows(c)==x),'?') for x in dots).rstrip()))
