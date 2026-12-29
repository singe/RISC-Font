from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json,sys,hashlib,subprocess,statistics,math,time

os.chdir(Path(__file__).resolve().parent)
sys.path[:0]=['../carbon','..']
from alphabet import rows
from fixture import fixture,pipeline
from capacity import wrap
engine=os.environ['ENGINE'];out=Path('evidence')/engine;out.mkdir(parents=True,exist_ok=True)
abc={tuple(rows(c)):chr(c) for c in range(126,31,-1)}
sha=lambda x:hashlib.sha256(x).hexdigest()
def read(n):
 pixels=page.evaluate("""n=>{
 const a=Array.from(document.querySelectorAll('canvas')).slice(1,n+1).map(c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data);
 return Array.from({length:n*32*7},(_,j)=>{
 let mask=0;
 for(let k=0;k<5;k++)if(a[Math.floor(j/224)][((5+(j%7)*4)*840+Math.floor(j/7)%32*24+k*4+2)*4+3]>128)mask+=16>>k;
 return mask
 })
 }""",n)
 return [''.join(abc.get(tuple(pixels[j:j+7]),'?') for j in range(i,i+224,7)).rstrip() for i in range(0,len(pixels),224)]
def verify(want):
 got=read(len(want));assert got==want,(got,want)
def ready():
 return page.evaluate("""()=>new Promise((resolve,reject)=>{
 const check=()=>{
 if(edit.disabled)return reject(Error(statusLine.textContent));
 if(finished===version)return resolve(parseFloat(statusLine.textContent.split(' ')[2]));
 setTimeout(check,20)
 };check()})""")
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
 page.locator('#edit').evaluate("""e=>new Promise(resolve=>{const check=()=>e.value.length>200?resolve(true):setTimeout(check,10);check()})""")
 return ready()
def stats(v):
 return dict(n=len(v),median=statistics.median(v),p95=sorted(v)[math.ceil(.95*len(v))-1],max=max(v),at_least_20=sum(t>=20 for t in v))
head=['$ fsck','OK','$ stat result','result 3584 19','$ status','0','$ cat big | lower | grep hello >',' result','$ stat big','big 8192 43']
setup,data=fixture()
for stage in sys.argv[1:] or ['write','read','audit']:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu']) if engine=='chromium' else getattr(p,engine).launch()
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
  page.goto(Path('Proof.html').resolve().as_uri())
  print(stage,browser.version,ready(),flush=True)
  page.on('dialog',lambda d:d.accept())
  times=[];report=dict(stage=stage,version=browser.version,submissions=times)
  if stage=='write':
   for s in setup+['stat big',pipeline,'status','stat result','fsck']:
    print(s[:16],command(s),flush=True)
   verify(head);save('Pipeline.txt')
   assert (out/'Pipeline.txt').read_bytes()==Path('../copy/Pipeline.txt').read_bytes()
   keys=page.evaluate('samples');assert len(keys)==1373,len(keys)
   report['typing']=stats(keys);report['keys']=keys
   report['pipeline_typing']=stats(keys[-len('statusstat resultfsck'+pipeline):-len('statusstat resultfsck')])
   report['document']=sha((out/'Pipeline.txt').read_bytes())
  elif stage=='read':
   report['open_ms']=load('Pipeline.txt');verify(head)
   for s in ['stat big','stat result','fsck','echo kept > note','cat note']:command(s)
   verify(['$ cat note','kept','$ echo kept > note','$ fsck','OK','$ stat result','result 3584 19','$ stat big','big 8192 43'])
   save('Continued.txt')
  elif stage=='audit':
   report['open_ms']=load('Continued.txt')
   command('cat note');verify(['$ cat note','kept'])
   lower=subprocess.check_output(['tr','A-Z','a-z'],input=data,env=dict(os.environ,LC_ALL='C'))
   result=subprocess.check_output(['grep','-aF','hello'],input=lower,env=dict(os.environ,LC_ALL='C'))
   for name,expected,size in [('big',data,1024),('result',result,896)]:
    recovered=bytearray()
    for i in range(0,len(expected),size):
     command(f'dd {name} piece {i} {size}');command('cat piece')
     lines=expected[i:i+size].decode().splitlines()
     actual=read(1+sum(len(wrap(line)) for line in lines))[1:]
     for line in lines:
      n=len(wrap(line));recovered.extend((''.join(actual[:n])+'\n').encode());actual=actual[n:]
    assert recovered==expected,(name,len(recovered),recovered[:100])
    report[name]=dict(bytes=len(recovered),sha256=sha(recovered))
   command('fsck');verify(['$ fsck','OK'])
  elif stage=='demo':
   page.click('#example');report['demo_ms']=ready();verify(head)
  assert page.evaluate('finished===version')
  page.screenshot(path=out/(stage+'.png'))
  (out/(stage+'.json')).write_text(json.dumps(report,indent=2))
  print('PASS',{k:v for k,v in report.items() if k not in ('keys','submissions')},flush=True)
  browser.close()
