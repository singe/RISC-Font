from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
sys.path[:0]=['../carbon','..']
from checks import ready,verify
from run_results import output_dir
out=output_dir('neon','webkit')
with sync_playwright() as p:
    browser=p.webkit.launch()
    page=browser.new_page(**p.devices['iPhone 15'])
    page.goto(Path('Carbon-Copy-Neon.html').resolve().as_uri())
    ready(page);verify(page,['$ fsck','OK'])
    page.screenshot(path=out/'mobile.png',full_page=True)
    page.tap('#fresh');ready(page)
    page.tap('#view')
    page.keyboard.insert_text('echo neon')
    ready(page);page.tap('#send');ready(page)
    verify(page,['$ echo neon','neon'])
    with page.expect_download() as dl:page.tap('#save')
    path=dl.value.path()
    assert path.read_text()[1:11]=='echo neon;'
    page.tap('#fresh');ready(page)
    with page.expect_file_chooser() as f:page.tap('#open')
    f.value.set_files(path)
    page.locator('#edit').evaluate("e=>new Promise(resolve=>{const check=()=>e.value.length>178?resolve(true):setTimeout(check,10);check()})")
    ready(page);verify(page,['$ echo neon','neon'])
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    print('mobile WebKit PASS')
    browser.close()
