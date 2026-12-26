from qt_test_support import *
w=editor(QFont.PreferFullHinting)
for line in sys.argv[1:]:
 w.clear();QTest.keyClicks(w,line);app.processEvents()
 im=w.viewport().grab().toImage()
 print(line,[min([y for y in range(90) if im.pixelColor(6+24*i,y).lightness()<128] or [-1]) for i in range(len(line))])
