"""Compare the paged C program with GNU cut, including redirected bytes."""
from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir
import subprocess,json
from test_redirect import batch,here
lines=['a:b:c:d','x::z','plain',':start','end:','one,two,three']
setup=['echo '+s+' >> f' for s in lines]
src=('\n'.join(lines)+'\n').encode()
cases=[]
for opts,spec,args in [
    ('','2','-d:'),('','2,1,1','-d:'),('','2-','-d:'),
    ('-s ','1-2','-d: -s'),('-o, ','1,3','-d: --output-delimiter=,'),
    ('-d, -o: ','1,3','-d, --output-delimiter=:'),
    ('','128','-d:'),('','1,3-4','-d:')]:
    want=subprocess.check_output(['cut','-f'+spec,*args.split()],input=src)
    cases.append(('fields '+opts+spec+' f > g',want,0,[]))
for spec in ('0','129','3-2','1,,2','1,','-x 1'):
    cases.append(('fields '+spec+' f > g',b'',2,[]))
records=batch(cases,setup,src)
(output_dir('carbon','native')/'fields.json').write_text(json.dumps(records,indent=2)+'\n')
print('PASS',len(records),'paged fields outputs, status, byte-for-byte files and replay')
