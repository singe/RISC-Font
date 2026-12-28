from playwright.sync_api import sync_playwright
from pathlib import Path
import os
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True,args=['--disable-gpu','--disable-accelerated-2d-canvas'])
    page=b.new_page(viewport={'width':1140,'height':860})
    errors=[]
    page.on('pageerror',lambda ex: errors.append(str(ex)))
    page.goto(Path('demo.html').resolve().as_uri())
    page.locator('#rr').click(timeout=30000)
    page.get_by_text('16 field values below',exact=False).wait_for(timeout=90000)
    print(page.locator('#pipelineResult').inner_text())
    assert page.locator('#sliceMeter').inner_text()=='10'
    assert page.locator('#log canvas').nth(2).get_attribute('aria-label')=='amber'
    page.wait_for_timeout(600)
    page.locator('#log').screenshot(path='evidence/browser.png')
    page.locator('#fieldCount').click()
    page.locator('#rr').click()
    page.get_by_text('Job complete. Change the stages',exact=False).wait_for(timeout=30000)
    print(page.locator('#pipelineResult').inner_text())
    assert page.locator('#sliceMeter').inner_text()=='9'
    assert page.locator('#log canvas').nth(2).get_attribute('aria-label')=='16 16 96'
    page.locator('#log').scroll_into_view_if_needed()
    print(page.locator('#log').evaluate('el=>[el.scrollTop,el.children[1].ariaLabel,el.children[2].ariaLabel]'))
    page.wait_for_timeout(900)
    page.locator('#log').screenshot(path='evidence/count.png')
    assert Path('evidence/browser.png').read_bytes()!=Path('evidence/count.png').read_bytes()
    for width in (1140,390):
        page.set_viewport_size({'width':width,'height':844})
        print(width,'overflow',page.evaluate('document.documentElement.scrollWidth - innerWidth'))
    assert not errors,errors
    print('PASS Chromium',b.version)
    b.close()
