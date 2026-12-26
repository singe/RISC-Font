"""Standalone Track A build. Fixed input strings, computed output."""
from editor.catalog import commands
from fontTools.pens.ttGlyphPen import TTGlyphPen
import json
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import newTable
from ttasm import Emitter, read

def build_editor(path, vm, reset, execute):
    # A shared, unlit row supplies all the contour geometry. Composite
    # wrappers provide only an input vector, never an output pattern.
    cmap = {k:v for k,v in vm['cmap'].items() if k < 128}
    glyphs = {n:vm['glyphs'][n] for n in ['.notdef', *cmap.values()]}
    metrics = {n:vm['metrics'][n] for n in glyphs}
    # Preserve leading blank columns in narrow bitmap letters and punctuation.
    for n in cmap.values():
        if glyphs[n].numberOfContours:
            metrics[n]=(600,min(x for x,y in glyphs[n].coordinates))
    glyphs['row']=vm['rowglyph']
    metrics['row']=(vm['COLS']*600+20,20)
    store_byte = max(vm['OPS'].values())+1
    launch = store_byte+1
    base = vm['MEM'] + vm['INPUT']
    ptr = vm['CLEARPTR']
    shared = vm['e']

    def store():
        shared.put(read(ptr),'SWAP','WS')
        shared.ws(ptr,read(ptr)+1)
    def run():
        # Stack on entry: reversed ASCII, byte count. Consume these before
        # resetting registers (the reset leaves guest input untouched).
        shared.ws(ptr,base)
        shared.put(store_byte,'LOOPCALL')
        shared.ws(read(ptr),0)
        shared.code.extend(reset)
        shared.ws(vm['MEM']+vm['STATE_FLAG'],0)
        shared.code.extend(execute)
        shared.code.append(0x00) # SVTCA[y]
        shared.put(0,'SCANCTRL')
        shared.put(vm['PIX'],'MPPEM',327680,'MUL',64000,'DIV','WS')
        shared.ws(vm['CELL'],0)
        shared.ws(vm['POINT'],0)
        shared.loop(vm['COLS'],vm['PAINTCELL'])
    shared.fdef(store_byte,store)
    shared.fdef(launch,run)
    rules=[]
    names={}
    entries={}
    sizes=[]
    for typed, command in commands():
        trigger='$'+typed+';'
        data=command.encode('ascii')
        if trigger in entries or not 0<len(data)<=vm['MAX_INPUT'] or 0 in data:
            raise ValueError(trigger)
        if command not in names:
            name=names[command]=f'cmd{len(names):04d}'
            g=Emitter()
            g.code.extend([0x40,len(data)+1,*data[::-1],len(data)]) # NPUSHB
            g.call(launch)
            pen=TTGlyphPen(glyphs)
            pen.addComponent('row',(1,0,0,1,0,0))
            glyphs[name]=pen.glyph()
            glyphs[name].program=g.program()
            metrics[name]=metrics['row']
            sizes.append(len(g.code))
        name=names[command]
        seq=' '.join(cmap[ord(c)] for c in trigger)
        rules.append(f'sub {seq} by {name};')
        entries[trigger]=dict(glyph=name,command=command)
    # Aliases select the same glyph, so they never duplicate VM code.
    Path(path).with_suffix('.json').write_text(json.dumps(entries,indent=2)+'\n')
    print(len(entries),'spellings,',len(names),'transcripts,',sum(sizes),'wrapper bytes')
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap);fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=900,descent=-200)
    fb.setupNameTable(dict(familyName='RISC Font Editor 12',styleName='Regular',
        fullName='RISC Font Editor 12 Regular',uniqueFontIdentifier='RISCFontEditor-v12',
        psName='RISCFontEditor12-Regular',version='Version 1.200'))
    fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200)
    fb.setupPost();fb.setupMaxp()
    for tag,src in [('fpgm','e'),('prep','prep')]:
        table=newTable(tag);table.program=vm[src].program();fb.font[tag]=table
    m=fb.font['maxp'];m.maxStorage=vm['SLOT_MAX'];m.maxFunctionDefs=launch+1
    m.maxStackElements=4608;m.maxZones=2;m.maxTwilightPoints=0;m.maxInstructionDefs=0
    m.maxSizeOfInstructions=max(sizes)
    addOpenTypeFeaturesFromString(fb.font,'languagesystem DFLT dflt; languagesystem latn dflt; feature rlig { '+' '.join(rules)+' } rlig;')
    fb.font.recalcTimestamp=False
    fb.font['head'].created=fb.font['head'].modified=3860000000
    fb.save(path)
