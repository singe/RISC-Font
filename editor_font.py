"""Standalone Track A build. Fixed input strings, computed output."""
from copy import deepcopy
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import newTable
from ttasm import Emitter

def build_editor(path, vm, reset, execute):
    # Use only printable glyphs and one flat screen per command. A single
    # line avoids composite/state points and the variation-axis interface.
    cmap = {k:v for k,v in vm['cmap'].items() if k < 128}
    glyphs = {n:vm['glyphs'][n] for n in ['.notdef', *cmap.values()]}
    metrics = {n:vm['metrics'][n] for n in glyphs}
    rules = []
    for n in range(1,11):
        command = f'run fib {n}'
        name = f'fib{n}'
        g = Emitter()
        g.code.extend(reset)
        g.ws(vm['MEM']+vm['STATE_FLAG'], 0)
        # Same zero-terminated guest input buffer as the axis decoder.
        for i,b in enumerate(command.encode('ascii').ljust(vm['MAX_INPUT']+1,b'\0')):
            g.ws(vm['MEM']+vm['INPUT']+i,b)
        g.code.extend(execute)
        g.code.append(0x00) # SVTCA[y]
        g.put(0,'SCANCTRL')
        g.put(vm['PIX'],'MPPEM',327680,'MUL',64000,'DIV','WS')
        g.ws(vm['CELL'],0)
        g.ws(vm['POINT'],0)
        g.loop(vm['COLS'],vm['PAINTCELL'])
        glyphs[name]=deepcopy(vm['rowglyph'])
        glyphs[name].program=g.program()
        metrics[name]=(vm['COLS']*600+20,20)
        seq=' '.join(cmap[ord(c)] for c in '$'+command+';')
        rules.append(f'sub {seq} by {name};')
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap);fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=900,descent=-200)
    fb.setupNameTable(dict(familyName='RISC Font Editor',styleName='Regular',
        fullName='RISC Font Editor Regular',uniqueFontIdentifier='RISCFontEditor-v11',
        psName='RISCFontEditor-Regular',version='Version 1.100'))
    fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200)
    fb.setupPost();fb.setupMaxp()
    for tag,src in [('fpgm','e'),('prep','prep')]:
        table=newTable(tag);table.program=vm[src].program();fb.font[tag]=table
    m=fb.font['maxp'];m.maxStorage=vm['SLOT_MAX'];m.maxFunctionDefs=max(vm['OPS'].values())+1
    m.maxStackElements=4608;m.maxZones=2;m.maxTwilightPoints=0;m.maxInstructionDefs=0
    m.maxSizeOfInstructions=len(g.code)
    addOpenTypeFeaturesFromString(fb.font,'languagesystem DFLT dflt; languagesystem latn dflt; feature rlig { '+' '.join(rules)+' } rlig;')
    fb.font.recalcTimestamp=False
    fb.font['head'].created=fb.font['head'].modified=3860000000
    fb.save(path)
