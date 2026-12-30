"""Round-trip every standalone usage page through the production font."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
os.chdir(Path(__file__).resolve().parent)
sys.path[:0]=['../carbon','..']
from checks import ready,verify
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('guide','../copy/guide.py')
guide=module_from_spec(spec)
spec.loader.exec_module(guide)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
    page=browser.new_page()
    page.on('dialog',lambda d:d.accept())
    page.goto(Path('Carbon-Copy-Neon.html').resolve().as_uri())
    ready(page)
    count=0
    def issue(cmd, expected):
        global count
        if count%24==0:
            page.click('#fresh')
            ready(page)
        page.keyboard.insert_text(cmd+';')
        ready(page)
        verify(page,['$ '+cmd,*expected])
        count+=1
    for keys,lines in guide.responses():
        for command in keys:
            if command=='programs':continue
            issue(command,lines)
    print('PASS',count,'command forms',len(guide.USAGE),'distinct names')
    page.click('#fresh')
    ready(page)
    count=1
    issue('uname -z',['Usage: uname [-a|-s|-r|-m]'])
    issue('status',['2'])
    issue('echo x -h',['x -h'])
    issue('load args',['LOADED'])
    issue('programs',['fib wc calc cp args','','[Above: ROM + loaded images]',*guide.INDEX])
    issue('unload args',['UNLOADED'])
    issue('programs',['fib wc calc cp','','[Above: ROM + loaded images]',*guide.INDEX])
    browser.close()
