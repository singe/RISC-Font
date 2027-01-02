"""Text typed into the guest. The demo stops before compilation."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from font.layout import sheet,slots,ORDINARY
from tests.carbon.mixed import data,setup

program=['int main(){','int c=getchar();','while(c!=-1){',
         "if(c>='A'&&c<='Z'){",'c=c+32;','}','putchar(c);','c=getchar();',
         '}','return 0;','}']
lines=[':'+s.replace(';','@') for s in program]
prepare=';'.join(setup[1:])+';'
body=prepare+'stat /data/big;'+';'.join(['ed l.c','a',*lines,'.','w','q'])+';'
demo=sheet[:1]+body+sheet[1:]
pipeline='cat /data/big | ./lower | grep hello > /tmp/result'
assert slots(body)+40<ORDINARY
if __name__=='__main__':
    Path(__file__).with_name('Kindling.txt').write_text(demo)
