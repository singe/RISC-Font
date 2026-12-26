from qt_test_support import *
w=editor()
for trigger,item in manifest.items():
    w.clear()
    QTest.keyClicks(w,trigger[:-1])
    before=pixels(w)
    QTest.keyClicks(w,';')
    expected=reference[item['command']]
    dots=[rows(ord(ch)) for ch in expected.ljust(32)]
    assert w.toPlainText()==trigger and pixels(w)==dots,(trigger,expected,pixels(w)[:4])
    QTest.keyClick(w,Qt.Key_Backspace)
    assert pixels(w)==before and w.toPlainText()==trigger[:-1],trigger
print('PASS',len(manifest),'typed triggers, result bitmaps, unchanged source and backspaces')
import random,string
alphabet="".join(chr(i) for i in range(32,127) if chr(i) not in ";|<>&$")
rng=random.Random(1301)
for text in list(alphabet)+["Hello  World!", "x"*32, "a b ", "  a", "a"*17]+["".join(rng.choices(alphabet,k=i)) for i in range(1,33)]:
    w.clear();w.insertPlainText("$echo "+text+";")
    assert pixels(w)==[rows(ord(ch)) for ch in text.ljust(32)],(text,pixels(w)[:4])
print("PASS streamed echo alphabet, lengths 1-32 and whitespace")
for trigger in ['$run fib 13;','$calc 99+1;','$echo a | xyz;','$xyz;']:
    w.clear()
    QTest.keyClicks(w,trigger)
    app.processEvents()
    assert pixels(w)==[rows(ord(ch)) for ch in trigger.ljust(32)],trigger
print('PASS four unsupported commands remain ordinary glyphs')
w=editor(QFont.PreferNoHinting)
for c in ['$run fib 8;','$calc 3+4;','$echo HI;','$echo new string 21;']:
    w.clear();QTest.keyClicks(w,c)
    assert pixels(w)==[[0]*7]*32,c
print('PASS hinting disabled gives blank output in fixed and streamed commands')
