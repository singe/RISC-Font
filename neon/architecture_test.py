"""Check the GSUB example and the actual expanded panel in all three engines."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
os.chdir(Path(__file__).resolve().parent)
sys.path[:0]=['../carbon','..']
from checks import ready,verify
from font.codec128 import BOOK,packed
assert BOOK[ord('8')]==(1,0,2,3,4)
assert packed(BOOK[ord('8')])==4252 and len(BOOK)==94
with sync_playwright() as p:
 for name in ['chromium','webkit','firefox']:
  b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu']) if name=='chromium' else getattr(p,name).launch()
  page=b.new_page()
  page.goto(Path('Carbon-Copy-Neon.html').resolve().as_uri())
  ready(page)
  page.keyboard.type('run fib 8;')
  ready(page)
  verify(page,['$ run fib 8','0 1 1 2 3 5 8 13'])
  page.click('#inspect')
  source=page.inner_text('#raw')
  assert 'run fib 8;' in source and '0 1 1 2 3 5 8 13' not in source
  page.click('#inspect')
  page.click('#about')
  assert page.locator('#architecture').is_visible()
  page.get_by_text('Follow one byte through the bridge').click()
  assert '4252' in page.inner_text('#architecture')
  page.get_by_text('Which parts run where?').click()
  for width in [1280,393,320]:
   page.set_viewport_size(dict(width=width,height=820))
   assert page.evaluate("document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth")
  page.keyboard.press('Escape')
  assert not page.locator('dialog').is_visible()
  print(name,b.version,'PASS')
  b.close()
