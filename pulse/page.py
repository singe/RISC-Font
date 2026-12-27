"""Package Pulse and the existing FreeType WASM in a self-contained page."""
from pathlib import Path
from io import BytesIO
import sys,hashlib,json,base64
from fontTools.ttLib import TTFont
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from bits import rows
def read_u(f):
    value=shift=0
    while True:
        b=f.read(1)[0]
        value|=(b&127)<<shift
        if b<128:return value
        shift+=7
def u(n):
    return bytes([n]) if n<128 else bytes([128|(n&127)])+u(n>>7)
def pack(data):return u(len(data))+data
def renderer():
    # Add public FreeType entry points to the export list only. Function IDs
    # and the original bridge's library pointer are specific to this exact build.
    data=(here.parent/'web/freetype-risc.wasm').read_bytes()
    assert hashlib.sha256(data).hexdigest()=='6998dcb62e9524e0c006e377307aa82e9b3a50e675a7c1ec9a6706bef8f3fdf1'
    f=BytesIO(data)
    out=f.read(8)
    while t:=f.read(1):
        body=f.read(read_u(f))
        if t==b'\x07':
            s=BytesIO(body)
            body=u(read_u(s)+3)+s.read()
            for name,idx in [('FT_New_Memory_Face',73),('FT_Set_Pixel_Sizes',82),('FT_Load_Glyph',26)]:
                body+=pack(name.encode())+b'\0'+u(idx)
        out+=t+pack(body)
    return out
def rules(path):
    # Serialize the two active GSUB lookups for a small, deterministic shaper.
    # No guest instruction, counter or command result is generated here.
    with TTFont(path) as f:
        gid=f.getGlyphID
        chars={v:chr(k) for k,v in f.getBestCmap().items()}
        ls=f['GSUB'].table.LookupList.Lookup
        assert [l.LookupType for l in ls[:2]]==[4,6]
        lig={''.join(chars[c] for c in [first,*r.Component]):gid(r.LigGlyph)
             for first,group in ls[0].SubTable[0].ligatures.items() for r in group}
        chain=ls[1].SubTable[0]
        assert chain.Format==2
        step={}
        for group in chain.ChainSubClassSet:
            if not group:continue
            for rule in group.ChainSubClassRule:
                assert (rule.BacktrackGlyphCount,rule.InputGlyphCount,rule.LookAheadGlyphCount,rule.SubstCount)==(1,1,0,1)
                sub=ls[rule.SubstLookupRecord[0].LookupListIndex].SubTable[0]
                for name,cls in chain.BacktrackClassDef.classDefs.items():
                    if cls==rule.Backtrack[0]:
                        step[gid(name)]={gid(k):gid(v) for k,v in sub.mapping.items()}
        assert len(step)==303
        return dict(lig=lig,step=step)
path=here/'Pulse19.ttf'
page=(here/'template.html').read_text()
for key,data in [('FONT',path.read_bytes()),('WASM',renderer())]:
    page=page.replace('@@'+key+'@@',base64.b64encode(data).decode())
page=page.replace('@@RULES@@',json.dumps(rules(path))).replace('@@ABC@@',json.dumps({','.join(map(str,rows(ord(c)))):c for c in '0123456789ABCDEF!'}))
(here/'demo.html').write_text(page)
