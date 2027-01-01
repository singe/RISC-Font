"""Standalone Track A build. Fixed commands, streamed echo, and an optional whole-line receiver."""
from experiments.editor.catalog import commands
from fontTools.pens.ttGlyphPen import TTGlyphPen
import json
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import newTable
from font.ttasm import Emitter, read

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
        shared.put(vm['PAINTCELL'],'LOOPCALL')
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
            g.put(vm["COLS"])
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
    # A one-cell receiver: every printable argument glyph calls the same
    # guest with one quoted byte. Shaping arranges cells in source order.
    from copy import deepcopy
    alphabet=''.join(chr(i) for i in range(32,127) if chr(i) not in ';|<>&$')
    chars=[cmap[ord(c)] for c in alphabet]
    outputs=[]
    cell=deepcopy(glyphs['row'])
    cell.numberOfContours=35
    cell.coordinates=type(cell.coordinates)(cell.coordinates[:140])
    cell.endPtsOfContours=cell.endPtsOfContours[:35]
    cell.flags=cell.flags[:140]
    glyphs['cell']=cell
    metrics['cell']=(600,20)
    for c in alphabet:
        name='out%02x'%ord(c)
        outputs.append(name)
        data=("echo "+chr(34)+c+chr(34) if c=="'" else "echo '"+c+"'").encode("ascii")
        g=Emitter()
        g.put(1)
        g.code.extend([0x40,len(data)+1,*data[::-1],len(data)])
        g.call(launch)
        pen=TTGlyphPen(glyphs)
        pen.addComponent('cell',(1,0,0,1,0,0))
        glyphs[name]=pen.glyph()
        glyphs[name].program=g.program()
        metrics[name]=metrics['cell']
        sizes.append(len(g.code))
    for name in ['leader','beginEcho','endEcho']:
        glyphs[name]=TTGlyphPen(None).glyph()
        metrics[name]=(0,0)
    prefix=' '.join(cmap[ord(c)] for c in '$echo ')
    end=cmap[ord(';')]
    # Context guards the entire trigger before consuming any text.
    starts=' '.join("sub uni0024' "+' '.join(prefix.split()[1:])+' '+'@arg '*n+end+' by leader;' for n in range(1,33))
    echo_rules=f"""
    @arg = [{' '.join(chars)}];
    @result = [{' '.join(outputs)}];
    lookup matchEcho {{ {starts} }} matchEcho;
    lookup hidePrefix {{ sub leader {' '.join(prefix.split()[1:])} by beginEcho; }} hidePrefix;
    lookup streamEcho {{
      sub beginEcho @arg' by @result;
      sub @result @arg' by @result;
    }} streamEcho;
    lookup finishEcho {{ sub @result {end}' by endEcho; }} finishEcho;
    """
    from experiments.editor.wc_rules import install
    wc_rules=install(glyphs,metrics,cmap,alphabet,launch,sizes)
    # Optional receiver: a host can pack one full command into 64 axes.
    # The glyph unpacks 7-bit pairs in reverse order before calling launch.
    # No input axes are required for the normal GSUB editor path.
    g=Emitter()
    g.put(vm['COLS'])
    g.code.append(0x91)
    for i in reversed(range(64)):
        g.put(base+2*i,'SWAP','WS')
    for i in reversed(range(64)):
        pair=read(base+2*i)
        g.put(pair.mod(128),pair.q(128))
    g.put(128)
    g.call(launch)
    pen=TTGlyphPen(glyphs)
    pen.addComponent('row',(1,0,0,1,0,0))
    glyphs['receive']=pen.glyph()
    glyphs['receive'].program=g.program()
    metrics['receive']=metrics['row']
    cmap[0xe000]='receive'
    sizes.append(len(g.code))
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap);fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=900,descent=-200)
    fb.setupNameTable(dict(familyName='RISC Font Editor 14',styleName='Regular',
        fullName='RISC Font Editor 14 Regular',uniqueFontIdentifier='RISCFontEditor-v14',
        psName='RISCFontEditor14-Regular',version='Version 1.400'))
    fb.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200)
    fb.setupPost();fb.setupMaxp()
    fb.setupFvar([(f'C{i:03}',0,0,16384,'Input pair') for i in range(64)],[])
    fb.setupGvar({})
    for tag,src in [('fpgm','e'),('prep','prep')]:
        table=newTable(tag);table.program=vm[src].program();fb.font[tag]=table
    m=fb.font['maxp'];m.maxStorage=vm['memory'].SLOT_MAX;m.maxFunctionDefs=launch+1
    m.maxStackElements=4608;m.maxZones=2;m.maxTwilightPoints=0;m.maxInstructionDefs=0
    m.maxSizeOfInstructions=max(sizes)
    addOpenTypeFeaturesFromString(fb.font,'languagesystem DFLT dflt; languagesystem latn dflt; feature rlig { lookup fixed { '+' '.join(rules)+' } fixed; '+echo_rules+wc_rules+' } rlig;')
    fb.font.recalcTimestamp=False
    fb.font['head'].created=fb.font['head'].modified=3860000000
    fb.save(path)
