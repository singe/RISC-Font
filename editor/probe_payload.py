"""Swap the guest pipe target in temporary glyphs while retaining GSUB.
Compare cat's actual byte stream as seen in the rendered bitmap."""
from pathlib import Path
import tempfile,subprocess,sys,os
from fontTools.ttLib import TTFont
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    f=TTFont(root/'RISC-Font-v1.4.ttf')
    count=0
    for name in f.getGlyphOrder():
        if not name.startswith(('pair','wcLen')):continue
        prog=f['glyf'][name].program
        data=bytes(prog.getBytecode())
        if name.startswith('pair'):
            # Each literal in the parent is PUSHB followed by its value.
            before=b''.join(bytes((176,b)) for b in b'cw | ')
            after=b''.join(bytes((176,b)) for b in b'tac| ')
        else:
            before,after=b'cw | ',b'tac| '
        assert before in data
        prog.fromBytecode(data.replace(before,after,1))
        count+=1
    f.save(p/'RISC-Font-v1.4.ttf')
    print('Replaced wc with cat in',count,'test glyphs',flush=True)
    (p/'with-font').write_bytes((root/'with-font').read_bytes())
    subprocess.run(['sh',str(p/'with-font'),'/usr/bin/python3',str(root/'check_payload.py')],check=True)
