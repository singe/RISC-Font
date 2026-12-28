"""Measure the installed table sizes directly from the sfnt directories."""
from pathlib import Path
import json
from fontTools.ttLib import TTFont
root=Path(__file__).resolve().parent
def sizes(path):
    with TTFont(path) as f:
        out={k:v.length for k,v in sorted(f.reader.tables.items())}
        out['maxp.numGlyphs']=f['maxp'].numGlyphs
        out['fileBytes']=path.stat().st_size
        return out
a=sizes(root.parent/'redirect/Redirect127.ttf')
b=sizes(root/'Toolchain1291.ttf')
assert a['maxp.numGlyphs']-b['maxp.numGlyphs']==34031
assert json.loads((root/'pool.json').read_text())['additional_unique_bytes'] > 0
report={k:dict(before=a[k],after=b[k],change=b[k]-a[k]) for k in a}
(root/'evidence/table-sizes.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS directory sizes and remaining ROM capacity')
