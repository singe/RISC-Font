"""Compile and execute in a stock Qt widget. Read the visible glyphs."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from tests.journal import test_restart as q
q.load(q.here/'Prompts.txt')
def submit(cmd,*expected):
    q.app.clipboard().setText(cmd+';')
    q.w.paste()
    q.app.processEvents()
    q.verify(['$']+q.wrap('$ '+cmd)+list(expected))
submit('mkdir bin')
submit('csrc l.c int main(void){int x=65@while(x-70){putchar(x)@x=x+1@}return x-28@}')
submit('cc l.c -o /bin/demo')
submit('/bin/demo','ABCDE')
submit('status','42')
submit('/bin/demo | lower','abcde')
submit('csrc a.c int main(){int a=1@int z=42@if(a){if(z==42){puts("OK")@}}return z+a@}')
submit('cc a.c')
submit('./a.out','OK')
submit('status','43')
submit('csrc c.c int main(){putchar(\'Z\')@return 5@}')
submit('cc c.c -o c')
submit('./c','Z')
for body in ('return u@','int a=3@int a=5@','return 2048@','return 3','puts("'+'a'*64+'")@'):
    submit('csrc b.c int main(){'+body+'}')
    submit('cc b.c -o c','cc: image >1024, unchanged' if body.startswith('puts') else 'cc: invalid source, unchanged')
    submit('status','2')
submit('./c','Z')
submit('cc c.c -o c.c','Usage error')
submit('cc c.c -o x junk','Usage error')
submit('cc nope.c','No such file')
submit('fsck','OK')
print('PASS arithmetic, loops, conditions, literals, paths, rejected input and preservation')
