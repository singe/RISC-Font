import os,random
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from bridge import Transport,QApplication
from font.bits import rows
app=QApplication([])
b=Transport()
rng=random.Random(1313)
alphabet=''.join(chr(i) for i in range(32,127) if chr(i) not in ';|<>&$')
for s in ['hello new world','x  x','Hello!',"don't stop", 'x'*32, chr(39)*32,' '*32,'  two   words  ',chr(34)*32,chr(92)*32,'abcabcabc',chr(39)*10+chr(34)*10+chr(92)*12]+[''.join(rng.choices(alphabet,k=i)) for i in range(1,33)]:
    arg=b.unpack('$echo '+s+';')
    assert arg==s.encode(),(s,arg)
    for wc in [False,True]:
        image,lit=b.send(arg,wc)
        expected=f'1 {len(s.split())} {len(s)+1}' if wc else s
        want=[bool(r & (16>>k)) for c in expected.ljust(32) for r in rows(ord(c)) for k in range(5)]
        assert lit==want,(s,wc,expected)
print('PASS 44 full shaped argument round trips and 44 whole-string wc checks')
