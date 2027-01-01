"""Run the same C source under GCC and in the font against GNU cut."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
from capacity import cut_file
from test_redirect import batch,here
import tempfile,subprocess,json,os
setup,source=cut_file()
env=dict(os.environ,LC_ALL='C')
def gnu(data,options):
    return subprocess.check_output(['cut',*options.split()],input=data,env=env)
def check_host():
    wrapper=r"""
#include <stdio.h>
#include "tasks/cut.c"
static unsigned pull(byte *p,unsigned n){return fread(p,1,n,stdin);}
static unsigned push(byte *p,unsigned n){return fwrite(p,1,n,stdout);}
int main(int argc,char **argv){
    byte buf[1792];
    return cut(pull,push,(byte **)(argv+1),buf);
}
"""
    samples=[source,b'',b'a:b:c',b'::\na::b\n:none:\nplain\n\n',b'X'*62+b'::bound\n',b'aa\tbb\tcc\n',b'a:'*761+b'X\n']
    with tempfile.TemporaryDirectory() as d:
        exe=d+'/cut'
        subprocess.run(['gcc','-I',here.parent/'userland','-Os','-x','c','-','-o',exe],input=wrapper.encode(),check=True)
        n=0
        for data in samples:
            for options in ['-f1','-f2','-s -f2','-d: -f1','-f2 -d:','-d : -f 3','-s -d: -f4','-d: -f11','-d: -f762','-d: -f1525']:
                got=subprocess.check_output([exe,*options.split()],input=data)
                assert got==gnu(data,options),(options,len(data))
                n+=1
    print('PASS',n,'host C vs GNU cut')
check_host()
cases=[]
for fields in ('-d: -f1','-d: -f2','-d : -f 3','-f4 -d:','-d: -f5','-d! -f2','-s -d! -f2','-d: -f10'):
    cases.append(('cat f|cut '+fields+' > g',gnu(source,fields),0,[]))
traces=batch(cases,setup,source)
second=gnu(source,'-d: -f2')
cases=[('cut -d: -f2 f|lower > g',second.lower(),0,[]),
       ('cut -d: -f2 < f|upper >> g',second.lower()+second.upper(),0,[]),
       ('cat f|cut -d: -f2|wc > g',b'16 16 96\n',0,[]),
       ('lower f|cut -d: -f2 > g',second.lower(),0,[]),
       ('cut -d: -f2 f|cut -dA -f1 > g',gnu(second,'-dA -f1'),0,[]),
       ('cat f|cut -d: -f0 > g',b'',2,[]),
       ('cut -d: -f2 f|cut -f > g',b'',2,[]),
       ('cut -d: -f2 f|cut -f9999 > g',b'',2,[]),
       ('cut -d: -f2 f|cut -dxx -f1 > g',b'',2,[]),
       ('cat f|cut -f0|wc > g',b'0 0 0\n',0,[])]
traces+=batch(cases,setup,source)
for value in ['a::c',':mid:', 'noDelimiter','']:
    data=value.encode()
    cmds=['write f'+(' '+value if value else '')]
    subset=[('cut '+op+' f > g',gnu(data,op),0,[]) for op in ('-d: -f1','-d: -f2','-d: -f3','-s -d: -f2')]
    traces+=batch(subset,cmds,data)
(output_dir('carbon','native')/'cut.json').write_text(json.dumps(traces,indent=2)+'\n')
print('PASS',len(traces),'cut checkpoints on release and readback fonts')
