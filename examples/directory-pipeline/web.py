from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json,sys,hashlib,subprocess,statistics,math,time

os.chdir(Path(__file__).resolve().parents[2]/'neon')
sys.path[:0]=['.','../carbon','..']
from tests.carbon.crossroads_fixture import fixture,pipeline
from tests.carbon.capacity import wrap
from run_results import output_dir
engine=os.environ['ENGINE'];out=output_dir('directory-pipeline',engine)/engine;out.mkdir(parents=True,exist_ok=True)
sha=lambda x:hashlib.sha256(x).hexdigest()
import checks
def read(n):return checks.read(page,n)
def verify(want):return checks.verify(page,want)
def ready():return checks.ready(page)
def command(s):
 for ch in s+';':
  page.keyboard.type(ch)
  ms=page.evaluate("""()=>finished===version?last:new Promise(resolve=>document.addEventListener('rendered',()=>resolve(last),{once:true}))""")
 times.append([s,ms]);return ms
def save(name):
 with page.expect_download() as dl:page.click('#save')
 dl.value.save_as(out/name)
def load(name):
 page.set_input_files('#file',out/name)
 page.locator('#edit').evaluate("""e=>new Promise(resolve=>{const check=()=>e.value.length>1000?resolve(true):setTimeout(check,10);check()})""")
 return ready()
def stats(v):
 return dict(n=len(v),median=statistics.median(v),p95=sorted(v)[math.ceil(.95*len(v))-1],max=max(v),at_least_20=sum(t>=20 for t in v))
head=['$ fsck','OK','$ stat /tmp/result','result 3584 19','$ status','0',*wrap('$ '+pipeline),'$ stat /data/big','big 8192 43']
setup,data=fixture()
for stage in sys.argv[1:] or ['write','read','audit']:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu']) if engine=='chromium' else getattr(p,'webkit' if engine=='mobile' else engine).launch()
  page=browser.new_page(**(p.devices['iPhone 15'] if engine=='mobile' else {'viewport':{'width':1100,'height':1000}}))
  page.on('pageerror',lambda e:print(e,flush=True))
  page.on('console',lambda m:print(m.text[:140],flush=True))
  page.add_init_script("""window.samples=[];window.last=0;let t,key;
  addEventListener('keydown',e=>{t=performance.now();key=e.key},true);
  document.addEventListener('rendered',()=>{
    document.getElementById('caret').getBoundingClientRect();
    last=performance.now()-t;
    if(key&&key!==';')samples.push(last);
    key=null
  });""")
  page.goto(Path('Carbon-Copy-Neon.html').resolve().as_uri())
  print(stage,browser.version,ready(),flush=True)
  page.on('dialog',lambda d:d.accept())
  times=[];report=dict(stage=stage,version=browser.version,submissions=times)
  if stage=='write':
   page.click('#fresh');ready()
   for s in setup+['stat /data/big',pipeline,'status','stat /tmp/result','fsck']:
    print(s[:16],command(s),flush=True)
   verify(head);save('Pipeline.txt')
   assert (out/'Pipeline.txt').read_bytes()==Path('../examples/directory-pipeline/Pipeline.txt').read_bytes()
   keys=page.evaluate('samples');assert len(keys)==sum(len(s) for s,_ in times),len(keys)
   report['typing']=stats(keys);report['keys']=keys
   report['pipeline_typing']=stats(keys[-len('statusstat /tmp/resultfsck'+pipeline):-len('statusstat /tmp/resultfsck')])
   report['document']=sha((out/'Pipeline.txt').read_bytes())
  elif stage=='read':
   report['open_ms']=load('Pipeline.txt');verify(head)
   command(pipeline);command('status');verify(['$ status','0'])
   for s in ['stat /data/big','stat /tmp/result','fsck','echo kept > note','cat note']:command(s)
   verify(['$ cat note','kept','$ echo kept > note','$ fsck','OK','$ stat /tmp/result','result 3584 19','$ stat /data/big','big 8192 43'])
   save('Continued.txt')
  elif stage=='audit':
   report['open_ms']=load('Pipeline.txt')
   verify(head)
   lower=subprocess.check_output(['tr','A-Z','a-z'],input=data,env=dict(os.environ,LC_ALL='C'))
   result=subprocess.check_output(['grep','-aF','hello'],input=lower,env=dict(os.environ,LC_ALL='C'))
   for name,expected,size in [('/data/big',data,1024),('/tmp/result',result,896)]:
    recovered=bytearray()
    for i in range(0,len(expected),size):
     command(f'dd {name} p {i} {size}');command('cat p')
     lines=expected[i:i+size].decode().splitlines()
     actual=read(1+sum(len(wrap(line)) for line in lines))[1:]
     for line in lines:
      n=len(wrap(line));recovered.extend((''.join(actual[:n])+'\n').encode());actual=actual[n:]
    assert recovered==expected,(name,len(recovered),recovered[:100])
    report[name]=dict(bytes=len(recovered),sha256=sha(recovered))
   command('fsck');verify(['$ fsck','OK'])
  elif stage=='demo':
   page.locator('.item',has_text='Cross-directory pipeline').click();report['demo_ms']=ready();verify(head)
  if stage in ('read','audit'):report['typing']=stats(page.evaluate('samples'))
  assert page.evaluate('finished===version')
  page.screenshot(path=out/(stage+'.png'))
  (out/(stage+'.json')).write_text(json.dumps(report,indent=2))
  print('PASS',{k:v for k,v in report.items() if k not in ('keys','submissions')},flush=True)
  browser.close()
