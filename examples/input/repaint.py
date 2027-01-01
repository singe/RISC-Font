"""Count CPU block calls across forced repaints in an instrumented test copy."""
import os
from pathlib import Path
import sys
import tempfile

from fontTools.ttLib import TTFont
here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path[:0] = [str(root/'tests/carbon'), str(root)]
os.environ.update(COMMON_FONT=str(root/'copy/RISCFont-v1.48.1.ttf'), TEST_FAMILY='RISC Font')
from native import Session, parts, run, outline, display, test_font
from font.ttasm import Emitter
from kernel.disk import pt
from kernel.foreground import WAIT
from cpu.isa import BLOCK

commands = (here/'ask.txt').read_text().split(';')[:-1] + ['rm pkg.b64','./ask','alpha','beta']
groups,screen = parts(commands)
counter = 26770  # unused twilight point between the disk flags and path map
with tempfile.TemporaryDirectory() as d, TTFont(test_font) as f:
    diagnostic = Path(d)/'probe.ttf'
    program = f['fpgm'].program
    raw = program.getBytecode()
    marker = bytes([0xb0, BLOCK, 0x2c])  # PUSHB BLOCK, FDEF
    assert raw.count(marker) == 1
    tick = Emitter()
    tick.put(counter,pt(counter)+1,'SCFS')
    program.fromBytecode(raw.replace(marker,marker+bytes(tick.code)))
    for group in groups[-3:]:
        # Expose two extra points of the last continuation for the probe.
        p = f['glyf'][f.getGlyphName(group[-1])].program
        e = Emitter()
        for i,v in enumerate([counter,WAIT],16):
            e.put(0,'SZP2',i,pt(v),1,'SZP2','SCFS')
        p.fromBytecode(p.getBytecode()+bytes(e.code))
    f.recalcBBoxes=False
    f.save(diagnostic)
    with Session(diagnostic) as s:
        def sample(group):
            points = outline(s,group[-1:]).points
            return points[16].y,points[17].y
        for group in groups[:-3]:
            assert run(s,group)
        last = 0
        for i, group in enumerate(groups[-3:]):
            assert run(s,group)
            count, waiting = sample(group)
            assert count > last and waiting == int(i<2),(i,count,last,waiting)
            last = count
            for _ in range(3):
                for old in reversed(groups[-3:][:i+1]):
                    assert run(s,old)
                display(s,screen)
                assert sample(group)==(count,waiting)
            print('PASS input phase',i,'CPU blocks',count,'waiting',waiting,'extra blocks on repaint',0)
        assert display(s,screen)[:10]==['> beta','beta','done','> alpha','alpha','second','INPUT','$ ./ask','first','INPUT']
