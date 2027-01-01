"""Package Carbon Paper and the existing FreeType WASM in a self-contained page."""
from pathlib import Path
from io import BytesIO
import sys,hashlib,json,base64
from fontTools.ttLib import TTFont
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from font.alphabet import rows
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
            body=u(read_u(s)+4)+s.read()
            body+=pack(b"functions")+b"\x01\x00"
            for name,idx in [('FT_New_Memory_Face',73),('FT_Set_Pixel_Sizes',82),('FT_Load_Glyph',26)]:
                body+=pack(name.encode())+b'\0'+u(idx)
        out+=t+pack(body)
    return out
def rules(path):
    # Compact serialization of the exact OpenType lookup coverage and mappings.
    with TTFont(path) as f:
        gid=f.getGlyphID
        t=f['GSUB'].table
        lookups=t.LookupList.Lookup
        classes=[];seen={}
        def cover(c):
            key=tuple(map(gid,c.glyphs))
            if key not in seen:
                seen[key]=len(classes)
                classes.append([key[0],key[-1]] if len(key)>2 and key[-1]-key[0]==len(key)-1 else [None,*key])
            return seen[key]
        passes=[];maps={}
        for idx in t.FeatureList.FeatureRecord[0].Feature.LookupListIndex:
            group=[]
            for ext in lookups[idx].SubTable:
                r=ext.ExtSubTable
                if ext.ExtensionLookupType==8:
                    assert r.Format==1 and not r.BacktrackCoverage
                    maps[idx]={gid(k):[gid(v)] for k,v in zip(r.Coverage.glyphs,r.Substitute,strict=True)}
                    group.append([cover(r.Coverage),[],list(map(cover,r.LookAheadCoverage)),idx])
                    continue
                assert r.Format==3 and len(r.InputCoverage)==len(r.SubstLookupRecord)==1
                ix=r.SubstLookupRecord[0].LookupListIndex
                sub=lookups[ix].SubTable[0].ExtSubTable
                m={gid(k):[gid(x) for x in (v if isinstance(v,list) else [v])] for k,v in sub.mapping.items()}
                first=next(iter(m.values()))
                delta=first[0]-next(iter(m)) if first else None
                maps[ix]=delta if delta is not None and all(v==[k+delta] for k,v in m.items()) else m
                group.append([cover(r.InputCoverage[0]),list(map(cover,r.BacktrackCoverage)),list(map(cover,r.LookAheadCoverage)),ix])
            passes.append([lookups[idx].LookupFlag,group,ext.ExtensionLookupType==8])
        return dict(ligatures=[gid(k) for k,v in f['GDEF'].table.GlyphClassDef.classDefs.items() if v==2],cmap={chr(k):gid(v) for k,v in f.getBestCmap().items()},classes=classes,passes=passes,maps=maps)
def build():
    from run_results import reports
    report_dir=reports('carbon',here/'evidence')
    target=here if report_dir==here/'evidence' else report_dir
    path=here/'Carbon136.ttf'
    page=(here/'template.html').read_text()
    page=page.replace("@@BANKNAMES@@",json.dumps({0:"—",**{v["id"]:k for k,v in json.loads((here/"banks.json").read_text()).items()}}))
    page=page.replace("@@BUDGET@@",(report_dir/"glyph-budget.json").read_text())
    for key,data in [('FONT',path.read_bytes()),('WASM',renderer())]:
        page=page.replace('@@'+key+'@@',base64.b64encode(data).decode())
    page=page.replace('@@RULES@@',json.dumps(rules(path),separators=(',',':'))).replace('@@ABC@@',json.dumps({','.join(map(str,rows(c))):chr(c) for c in range(126,31,-1)}))
    for key in ('draft','ready','cut'):
        page=page.replace('@@'+key.upper()+'@@',base64.b64encode((here.parent/'tests/carbon/fixtures'/(key+'.png')).read_bytes()).decode())
    sheet=(here/'Prompts.txt').read_text(encoding='utf-8')
    page=page.replace('@@PROMPTS@@',json.dumps(sheet))
    from font.layout import WINDOW,BULK,EXTRA,POINTS,BLOCKS,BAND,CELLS
    page=page.replace("@@BAND@@",str(BAND)).replace("@@CELLS@@",str(CELLS))
    page=page.replace('@@EXTRA@@',str(EXTRA)).replace('@@POINTS@@',str(POINTS)).replace('@@QUANTUM@@',f'{128*BLOCKS:,}')
    page=page.replace('@@WINDOW@@',str(WINDOW)).replace('@@BULK@@',json.dumps(BULK))
    page=page.replace('@@PREVIEW@@',json.dumps({chr(c):rows(c) for c in range(32,127)}))
    page=page.replace('@@UNIX@@',(report_dir/'unix.json').read_text())
    page=page.replace('@@TESTS@@',(report_dir/'cases.json').read_text())
    probe=json.loads((here.parent/'tests/carbon/fixtures/robin.json').read_text())
    from tests.carbon.capacity import common_file,cut_file,cabinet
    page=page.replace('@@SIZE@@',f'{path.stat().st_size:,}')
    page=page.replace('@@LONGTIMES@@',(report_dir/'long-times.json').read_text())
    page=page.replace('@@DISKJOBS@@',json.dumps(''.join(cmd+';' for cmd,_ in cabinet()[0][:44])+'fsck;df;'))
    from tests.carbon.fixture import fixture,pipeline
    jobs=fixture()[0]+['stat big',pipeline,'status','stat result','fsck']
    page=page.replace('@@LONGJOBS@@',json.dumps(';'.join(jobs)+';')).replace('@@LONGCMD@@',json.dumps(pipeline))
    from html import escape
    page=page.replace('@@FIELDS@@',json.dumps([cmd[5:-5] for cmd in cut_file()[0]]))
    page=page.replace('@@SOURCE@@',escape('\n'.join('/* '+src.name+' */\n'+src.read_text() for src in sorted((here.parent/'userland/tasks').iterdir()) if src.suffix in ('.c','.h'))))
    page=page.replace('@@MIXED@@',json.dumps([cmd[5:-5] for cmd in common_file()[0]]))
    page=page.replace('@@POOL@@',(here/'pool.json').read_text())
    page=page.replace('@@STACKS@@',json.dumps(probe['checkpoints']))
    page=page.replace('@@TIMINGS@@',(report_dir/'timings.json').read_text())
    (target/'demo.html').write_text(page)
if __name__=='__main__':build()
