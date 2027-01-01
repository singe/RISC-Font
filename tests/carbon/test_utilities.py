"""Test real glyph execution, then check every byte of the guest files on replay."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from test_redirect import batch,here
from capacity import cut_file
import base64,subprocess,json,os
def unix(cmd,data=b''):
    return subprocess.check_output(cmd.split(),input=data,env=dict(os.environ,LC_ALL='C'))
checks=[]
names=set()
def add(command,want=None,status=0):
    if want is None:want=unix(command,src)
    checks.append((command.replace(chr(92),chr(92)*2)+' > g',want,status,[]))
    names.add(command.split()[0])
def flush():
    reports.extend(batch(checks,setup,src));checks.clear()
reports=[]
lines=['apple','apple','ax','pear','plum']
setup=['echo '+s+' >> f' for s in lines]
src=('\n'.join(lines)+'\n').encode()
for cmd in ['basename /tmp/path/file.txt','basename /alpha//','basename /','dirname /tmp/path/file.txt',
            'dirname file','dirname /a','expr length hello','expr length abcdefghijk',
            'printf %s:%s red green',r'printf %s\n foo bar',r'printf 100%%\n',
            'test same = same','test a != b']:
    add(cmd,unix(cmd))
add('test x = y',b'',1)
add('test -z hello',b'',1)
add('printf %q foo',b'',2)
add('expr length',b'',2)
add('basename /a/beta|upper',b'BETA\n')
flush()
for op in ['fold -w3','strings','strings -2','xargs','nl -ba -w1 -s:','paste -sd,','paste -s','base64','base32','expand','unexpand','od -An -tx1 -v']:
    add(op+' f',unix(op,src))
add('xxd -p f',src.hex().encode()+b'\n')
add('look app f',b'apple\napple\n')
add('look z f',b'',1)
add('colrm 2 3 f',b'ale\nale\na\npr\npm\n')
add('colrm 3 f',b'ap\nap\nax\npe\npl\n')
add('unix2dos f',src.replace(b'\n',b'\r\n'))
add('dos2unix f',src)
add('unix2dos f|dos2unix',src)
add('paste -sd, f|upper',unix('paste -sd,',src).upper())
add('cat f|look app|xargs',b'apple apple\n')
add('fold -w0 f',b'',2)
add('strings -0 f',b'',2)
flush()
for cmd in [r'printf A\tB\n|expand',r'printf \tfoo\n|expand|unexpand',r'printf %s\n one two|paste -sd,',r'printf %s\n a b|nl -ba -w1 -s:',r'printf %s\n a b|base64']:
    data=b''
    for op in cmd.split('|'):data=unix(op,data)
    add(cmd,data)
for n in [1,2,3,4,5,46,47,48,57,58,95]:
    data=b'a'*n
    for op in ('base32','base64'):
        add('printf '+data.decode()+'|'+op,unix(op,data))
    if len(checks)>10:flush()
if checks:flush()
setup,src=cut_file()
fields=unix('cut -d: -f2',src)
for op in ['paste -sd,','base64','base32','xargs','nl -ba -w1 -s:','fold -w3']:
    add('cat f|cut -d: -f2|'+op,unix(op,fields))
add('cut -d: -f2 f | paste -sd, | upper',unix('paste -sd,',fields).upper())
add('cut -d: -f2 f|unix2dos|dos2unix',fields)
add('paste -sd, f',unix('paste -sd,',src))
add('look 00 f',src.splitlines(True)[0])
flush()
(output_dir('carbon','native')/'utilities.json').write_text(json.dumps(reports,indent=2)+'\n')
print('PASS',len(reports),'utility checks including full file, status, file bytes and replay')
