"""Measure the installed table sizes directly from the sfnt directories."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from pathlib import Path
import json
from fontTools.ttLib import TTFont
root=CARBON
def sizes(path):
    with TTFont(path) as f:
        out={k:v.length for k,v in sorted(f.reader.tables.items())}
        out['maxp.numGlyphs']=f['maxp'].numGlyphs
        out['fileBytes']=path.stat().st_size
        return out
a=sizes(TESTS/'carbon/fixtures/Redirect127.ttf')
b=sizes(root/'Carbon136.ttf')
assert a['maxp.numGlyphs']-b['maxp.numGlyphs']==14877
assert json.loads((root/'pool.json').read_text())['additional_unique_bytes'] > 0
report={k:dict(before=a[k],after=b[k],change=b[k]-a[k]) for k in a}
(output_dir('carbon','native')/'table-sizes.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS directory sizes and remaining ROM capacity')
