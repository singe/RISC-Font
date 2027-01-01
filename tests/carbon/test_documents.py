"""Independent writer for interoperability, malformed inputs and full binary coverage."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from paper import *
from kernel.checkpoint import RECORD
import json
def encode(records):
    symbols=[VERSION];a=1;b=0
    for name,body in records:
        n=len(body)
        digits=list(name.ljust(7,b'\0'))+[n%4096,n//4096]
        for i in range(0,n,3):
            x=int.from_bytes(body[i:i+3],'little')
            digits.extend([x%4096,x//4096])
        for value in digits+[4096]:
            a=(a+value+1)%2**24
            b=(b+a)%2**24
        symbols.extend(BASE+d for d in digits);symbols.append(RECORD)
    symbols.extend(BASE+d for d in [a%4096,a//4096,b%4096,b//4096])
    return ''.join(map(chr,symbols+[END]))
def pad(files):return encode(files+[(b'',b'')]*(32-len(files)))
raw=bytes(range(256))*32
good=pad([(b'bin',raw),(b'a',b'Z'),(b'A',b'')])
with restore(good) as s:
    assert save(s)==good
    assert execute(s,['stat bin','fsck'])[:4]==['$ fsck','OK','$ stat bin','bin 8192 43']
small=pad([(b'x',b'hello')])
def changed(doc,i):
    return doc[:i]+chr(ord(doc[i])+1)+doc[i+1:]
bad={'empty':'','unknown version':chr(VERSION+1)+small[1:],'truncated':small[:-1],
     'bad payload':changed(small,10),'bad checksum':changed(small,len(small)-4),
     'missing word':small[:10]+small[12:],'trailing':small+chr(BASE),
     'duplicate version':small[0]+small,'concatenated':small*2,'invalid alphabet':'x'+small,
     'prefix':chr(BASE)+small,'duplicate filename':pad([(b'a',b''),(b'a',b'1')]),
     'invalid name':pad([(b'a\0b',b'')]),'unnamed data':pad([(b'',b'bad')]),
     'too large':pad([(b'big',raw+b'1')]),'disk overflow':pad([(str(i).encode(),raw) for i in range(9)]),
     'missing slot':encode([(b'',b'')]*31)}
with Session(font) as live:
    execute(live,['echo untouched > safe'])
    baseline=save(live)
    for label,text in bad.items():
        try:restore(text).close()
        except ValueError:pass
        else:raise AssertionError(label)
        assert save(live)==baseline
        print('PASS reject',label)
(output_dir('carbon','native')/'rejection.json').write_text(json.dumps(list(bad),indent=2)+'\n')
print('PASS independent 8192 binary bytes, 256 byte values and live volume preservation')
