"""Run every guide example with its prerequisites in Chromium."""
import sys,os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path[:0]=['../carbon','..']
from checks import read,ready
from catalog import catalog
from tests.carbon.fixture import fixture
from run_results import output_dir
out=output_dir('neon','chromium')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
 page=b.new_page()
 page.goto(Path('Carbon-Copy-Neon.html').resolve().as_uri())
 ready(page)
 page.on('dialog',lambda d:d.accept())
 results={}
 for group,examples in catalog.items():
  page.click('#fresh');ready(page)
  def seed(commands):
   page.keyboard.insert_text(';'.join(commands)+';');ready(page)
  if group.startswith('PIPES'):seed(['echo neon > note'])
  if group.startswith('TABLES'):seed(['echo 1:CYAN > rgb','echo 2:PINK >> rgb','echo 3:VIOLET >> rgb'])
  for cmd,desc in examples:
   if ' big ' in cmd and not page.evaluate('body().includes("cp src big;")'):
    seed(fixture()[0])
   page.keyboard.insert_text(cmd+';');ready(page)
   lines=read(page,6)
   print(cmd,lines[:3],flush=True)
   results[cmd]=lines
 (out/'catalog.json').write_text(json.dumps(results,indent=2))
 assert len(results)==sum(map(len,catalog.values()))
 assert not any('ERR' in v or '!!' in v for v in results.values())
 b.close()
