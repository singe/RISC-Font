"""Negative control for fsck. Give two files the same physical block."""
from repo_paths import CARBON, TESTS
from native import *
from kernel.disk import DIRECTORY,WIDTH,pt
from font.ttasm import Emitter
from fontTools.ttLib import TTFont
import tempfile
font=here/'Carbon136.ttf'
groups,screen=parts(['echo a > a','echo b > b','fsck','fsck','status'])
with tempfile.TemporaryDirectory() as d,TTFont(font) as f:
    gid=max(i for i,n in enumerate(f.getGlyphOrder()) if f['glyf'][n].isComposite()
            and getattr(f['glyf'][n],'program',None) and
            f['glyf'][n].components[0].glyphName==f['glyf'][f.getGlyphName(groups[-1][-1])].components[0].glyphName)
    assert all(gid not in g for g in groups)
    e=Emitter();e.code.append(0)
    e.put(0,'SZP2',DIRECTORY+WIDTH+13,pt(DIRECTORY+13),'SCFS')
    f['glyf'][f.getGlyphName(gid)].program=e.program()
    probe=Path(d)/'duplicate.ttf'
    f.recalcBBoxes=False;f.save(probe)
    with Session(probe) as s:
        for ids in groups[:3]:assert run(s,ids)
        outline(s,[gid])
        for ids in groups[3:]:assert run(s,ids)
        rows=display(s,screen)
        assert rows[:6]==['$ status','1','$ fsck','BAD FS','$ fsck','OK'],rows[:6]
print('PASS duplicate ownership detected after clean fsck')
