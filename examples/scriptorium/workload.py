"""Ordinary journal text, shared by the demo and restart tests."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from font.layout import sheet, slots, ORDINARY
from tests.carbon.mixed import setup, data

program = """truncate hits 0
cat $1 | lower | grep hello > hits
if fail
echo missing > $2
exit 7
fi
let n 0
while read hits
add n 1
done
echo matches $n > $2""".splitlines()
prepare = ';'.join(setup[1:])+';'
body = prepare+';'.join(['ed report','a',*program,'.','w','q'])+';'
demo = sheet[:1]+body+sheet[1:]
assert slots(body)+25<ORDINARY
if __name__=='__main__':
    Path(__file__).with_name('Scriptorium.txt').write_text(demo)
