"""Find ordinary decimal inputs that use the same execution glyph. Tests only."""
def address(s,p):
    text=s+' | grep '+p
    b=h=0
    for c in text:b=[6,3,0,4,5,1,7,2][b]^((ord(c)^ord(c)>>3)%8)
    for c in reversed(text):h=(h*17+ord(c))%167
    return b,(len(p)-1+2*len(s))%12,h
def pairs():
    used=set()
    first={}
    for i in range(100000):
        s='test %05d'%i
        k=address(s,'t')
        if k in used:continue
        if k in first:
            used.add(k)
            yield first[k],s
        else:first[k]=s
if __name__=='__main__':
    import itertools
    print(list(itertools.islice(pairs(),5)))
