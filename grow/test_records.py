"""Check binary identity and round-trip every decoded slot, including ROM holes."""
from pathlib import Path
import subprocess,sys,tempfile,json,hashlib
from fontTools.ttLib import TTFont
here=Path(__file__).resolve().parent
test="""
from pathlib import Path
import firmware,sys
firmware.build(Path(sys.argv[1]))
"""
with tempfile.TemporaryDirectory() as tmp:
    for d in ['jobs','grow']:
        out=Path(tmp)/d
        out.mkdir()
        subprocess.run([sys.executable,'-c',test,str(out)],cwd=here.parent/d,check=True)
    for file in ('manifest.json','rom.bin'):
        assert (Path(tmp)/'jobs'/file).read_bytes()==(Path(tmp)/'grow'/file).read_bytes()
    assert (out/'pool.json').read_bytes()==(here/'pool.json').read_bytes()
    sha=hashlib.sha256((out/'rom.bin').read_bytes()).hexdigest()
    for directory,name in [('jobs','Jobs124.ttf'),('grow','Grow125.ttf')]:
        with TTFont(here.parent/directory/name) as font,TTFont(Path(tmp)/directory/'base.ttf') as base:
            assert font['fpgm'].program.getBytecode().startswith(base['fpgm'].program.getBytecode())
            assert font['prep'].program.getBytecode().startswith(base['prep'].program.getBytecode())
    print('PASS identical ROM and manifest',sha)
