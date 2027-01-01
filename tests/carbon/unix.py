"""Generate offline fixtures with Linux tools in the C locale, outside the font."""
from repo_paths import CARBON, TESTS
import os,subprocess,tempfile,json
from pathlib import Path
files={'f':['pear','pear','apple','pear'],'n':['10','2','-3','2'],'m':['AbA','aba','bar','foo']}
commands="""sort f
sort -r f
sort -u f
sort -ru f
sort n
sort -n n
sort -nr n
sort -n -u n
sort -nru n
uniq f
uniq -c f
uniq -d f
uniq -cd f
uniq -d m
sort f | uniq
sort f | uniq -c
sort f | uniq -c | sort -nr
cat f | sort -u
grep a m
grep -i aba m
grep -v a m
grep -iv aba m
grep -c a m
grep -ic aba m
grep -n a m
grep -in aba m
grep -o a m
grep -ion ab m
grep absent f
grep -c absent f
echo banana | grep -o an
echo aaaa | grep -o aa
echo -nxx | grep -- -n
sed s/ea/EE/ f
sed s/a/X/g m
sed /pear/d f
echo hello | sed s/hell/y/
echo banana | sed s/an/X/g
echo banana | sed s/an//g
sort -u f | sed s/pear/plum/
grep -i a m | sort -r
sort f | uniq -d | grep pear
grep -v pear f | uniq -c
echo abc | grep z | sort""".splitlines()
def generate():
    steps=[]
    with tempfile.TemporaryDirectory() as directory:
        for name,lines in files.items():
            (Path(directory)/name).write_text(''.join(s+'\n' for s in lines))
            for i,s in enumerate(lines):
                steps.append([f'echo {s} '+('>> ' if i else '> ')+name,''])
        for cmd in commands:
            assert len(cmd)<=30,cmd
            data=b''
            for stage in cmd.split('|'):
                proc=subprocess.run(stage.split(),cwd=directory,input=data,capture_output=True,env=dict(os.environ,LC_ALL='C'))
                assert proc.returncode in (0,1) and not proc.stderr,(cmd,proc)
                data=proc.stdout
            lines=data.decode('ascii').splitlines()
            assert len(lines)<=4 and all(len(s)<=32 and s==s.rstrip() for s in lines)
            steps.extend([[cmd,'\n'.join(lines)],['status',str(proc.returncode)]])
    assert len(steps)==100
    return steps
if __name__=='__main__':
    steps=generate()
    from carbon.run_results import output_dir
    (output_dir('carbon','unix')/'unix.json').write_text(json.dumps(steps,indent=1)+'\n')
    print(len(commands),'Linux reference pipelines;',len(steps),'steps with setup and exit codes')
