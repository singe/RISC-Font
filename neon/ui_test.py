from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json,sys
sys.path[:0]=['../carbon','..']
import checks as probe
def read(n):return probe.read(page,n)
def verify(want):return probe.verify(page,want)
def ready():return probe.ready(page)
engine=os.getenv('ENGINE','chromium')
from run_results import output_dir
out=output_dir('neon',engine)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu']) if engine=='chromium' else getattr(p,engine).launch()
 page=browser.new_page(viewport=dict(width=1380,height=980))
 page.on('pageerror',lambda e:print('ERROR',e,flush=True))
 page.on('dialog',lambda d:d.accept())
 page.goto(Path('Carbon-Copy-Neon.html').resolve().as_uri())
 ready()
 def typeit(s):
  page.keyboard.type(s);ready()
 def press(k):
  page.keyboard.press(k);ready()
 def js(s):return page.evaluate(s)
 checks={}
 for i in range(6):
  if i:page.locator('.item').nth(i).click();ready()
  text=read(11);print(i,text,flush=True)
  assert 'ERR' not in text and '!!' not in text
  assert ['OK','-rw- go 7 1','LOADED','3:violet','Vowels: 4','Vowels: 2'][i] in text
  checks[str(i)]=text
  page.click('#insert');ready()
  assert js('draft()===el("snippet").textContent')
  press(';')
  print('try',read(5),flush=True)
  assert read(5)[1]==['NEON','north','3:one','CYAN,PINK,VIOLET','Vowels: 2','Vowels: 5'][i]
  checks[str(i)+' inserted']=read(5)
 page.click('#fresh');ready()
 typeit('echo ht');press('ArrowLeft');typeit('i');press('Delete');press('End');press(';');verify(['$ echo hi','hi'])
 press('ArrowUp');assert js('draft()')=='echo hi'
 press('ArrowDown');assert not js('draft()')
 typeit('ls');press('Enter');assert js('draft()')=='ls'
 page.click('#shortcut');press('Enter');verify(['$ ls','$ echo hi','hi'])
 page.click('#commands');page.fill('#search','fib');page.locator('#entries button').first.click();ready();press('Enter');verify(['$ run fib 8','0 1 1 2 3 5 8 13'])
 page.click('#inspect');assert 'run fib 8;' in page.inner_text('#raw') and '3 5 8' not in page.inner_text('#raw')
 page.click('#inspect');page.click('#plus');assert page.inner_text('#scale')=='110%'
 page.click('#wide');press('Escape');assert not js('document.body.classList.contains("focused")')
 page.click('#help');press('Escape');page.click('#about');page.click('#close')
 for w in [360,393,600,768,900,1180]:
  page.set_viewport_size({'width':w,'height':840})
  assert js('document.documentElement.scrollWidth<=innerWidth'),w
 (out/(engine+'-ui.json')).write_text(json.dumps(checks,indent=2))
 print('UI PASS')
 browser.close()
