"""First-load cache model. Used for diagnosis, never used by the font or renderer."""
from pathlib import Path
import json,collections
cases=json.loads(Path(__file__).with_name('cases.json').read_text())
PERM=[6,11,0,4,13,3,15,8,9,1,10,12,5,14,2,7]
def simulate(b,h):
    seen=set()
    mem={}
    keys={}
    total=collections.Counter()
    for s,p in cases:
        bank=0
        for c in s+' | grep '+p:
            bank=(3*bank+ord(c))%b if b==11 else PERM[bank]^(ord(c)%b)
        def rev(msg):
            code=0
            for c in reversed(msg):code=(17*code+ord(c))%h
            return code
        key=(bank,len(p),rev(s+' | grep '+p))
        for i,x in list(enumerate(s))+list(enumerate(p,24))+[(36,len(s))]:
            if (bank,i,x) not in seen:mem[bank,i]=x
            seen.add((bank,i,x))
        def string(start,n):return ''.join(mem.get((bank,i),'?') for i in range(start,start+n))
        a=string(0,mem[bank,36])
        t=string(24,len(p))
        if key in keys:total['reader reuse']+=1
        elif (a,t)==(s,p):total['intact']+=1
        elif rev(a+' | grep '+t)==key[2]:total['undetected']+=1
        else:total['rejected']+=1
        keys[key]=(s,p)
    print(b,h,total)
if __name__=='__main__':
    simulate(11,211)
    simulate(16,59)
