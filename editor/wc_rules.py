"""Font-only wc. Exact short inputs use component points. Longer inputs
are deliberately lossy: reduce to (length, word count, last-is-space).
No result digits or guest output are built into the rules.
"""
from fontTools.pens.ttGlyphPen import TTGlyphPen
from font.ttasm import Emitter, Expr

def install(glyphs,metrics,cmap,alphabet,launch,sizes):
    def add(name,pen,program=None,width=0):
        glyphs[name]=pen.glyph()
        metrics[name]=(width,20 if width else 0)
        if program:
            glyphs[name].program=program.program()
            sizes.append(len(program.code))
    def blank(name):
        add(name,TTGlyphPen(None))
        return name
    def seq(text):
        return ' '.join(cmap[ord(c)] for c in text)
    def screen():
        p=TTGlyphPen(glyphs)
        p.addComponent('row',(1,0,0,1,0,0))
        return p
    # Child hints set a zero-width contour's first Y coordinate to its
    # ASCII byte. In the parent, read current points, not original points.
    for c in alphabet:
        p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((0,50));p.closePath()
        g=Emitter();g.code.append(0);g.put(0,ord(c),'SCFS')
        add('byte%d'%ord(c),p,g)
    def exact(text):
        name='pair'+'_'.join(str(ord(c)) for c in text)
        pen=screen()
        for c in text:
            pen.addComponent('byte%d'%ord(c),(1,0,0,1,0,0))
        g=Emitter();g.code.append(0)
        g.put(32,*b'cw | ')
        for i in reversed(range(len(text))):
            g.put(32*35*4+i*2,Expr([0x46]),92) # GC[0], guest escape
        g.put(*b' ohce',10+2*len(text))
        g.call(launch)
        add(name,pen,g,metrics['row'][0])
        return name

    # Validate the complete syntax before consuming the dollar sign.
    blank('shortWC');blank('longWC')
    suffix=seq(' | wc;')
    start=seq('echo ')
    feature=['lookup validateWC {']
    for n in range(1,33):
        label='shortWC' if n<=2 else 'longWC'
        feature.append("sub uni0024' "+start+' '+'@arg '*n+suffix+' by '+label+';')
    feature.append('} validateWC;')
    # One selector per first byte; split second-byte lookups to keep
    # offsets small. Only the final composite has a guest invocation.
    sels=[blank('sel%d'%ord(c)) for c in alphabet]
    feature.append('lookup shortHead {')
    for name,c in zip(sels,alphabet):
        feature.append(f'sub shortWC {start} {seq(c)} by {name};')
    feature.append('} shortHead;')
    for i,(name,c) in enumerate(zip(sels,alphabet)):
        feature.append(f'lookup pair{i} {{')
        feature.append(f'sub {name} {suffix} by {exact(c)};')
        for d in alphabet:
            feature.append(f'sub {name} {seq(d)} {suffix} by {exact(c+d)};')
        feature.append(f'}} pair{i};')

    # Count in GSUB for n >= 3. Consume the delimiter space as one
    # extra zero-word step; it always leaves the accumulator outside a word.
    initial=blank('startWC')
    blank('wordWC');blank('spaceWC')
    feature.append(f'lookup longHead {{ sub longWC {start} by {initial}; }} longHead;')
    feature.append('@previousWC = [startWC wordWC spaceWC];')
    feature.append('@nonSpaceWC = ['+seq(alphabet.replace(' ',''))+'];')
    feature.append("""lookup tokenizeWC {
        sub @previousWC uni0020' by spaceWC;
        sub @previousWC @nonSpaceWC' by wordWC;
    } tokenizeWC;""")
    active={(0,False):initial}
    final=[]
    for depth in range(1,34):
        next_states={}
        feature.append(f'lookup fold{depth} {{')
        for (words,inside),name in active.items():
            for now in (False,True):
                k=words+int(now and not inside)
                dest=f's{depth}w{k}i{int(now)}'
                if (k,now) not in next_states:
                    next_states[k,now]=blank(dest)
                symbol='wordWC' if now else 'spaceWC'
                feature.append(f'sub {name} {symbol} by {dest};')
        feature.append(f'}} fold{depth};')
        active=next_states
        n=depth-1
        if n<3:continue
        for (k,inside),name in active.items():
            if inside:continue
            # Representative string: exactly k runs of x padded to n bytes.
            # The RISC-V pipeline still executes both commands, but sees
            # only the representative. This is NOT general string transport.
            rep=' '.join(['x']*k).ljust(n)
            assert len(rep)==n
            data=("echo '"+rep+"' | wc").encode('ascii')
            g=Emitter();g.put(32)
            g.code.extend([0x40,len(data)+1,*data[::-1],len(data)])
            g.call(launch)
            target=f'wcLen{n}Words{k}'
            add(target,screen(),g,metrics['row'][0])
            final.append(f"sub {name} {seq('| wc;')} by {target};")
    feature.extend(['lookup displayWC {',*final,'} displayWC;'])
    return '\n'.join(feature)
