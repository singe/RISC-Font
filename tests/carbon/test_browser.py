from repo_paths import CARBON, TESTS
from carbon.run_results import output_dir, reports
run_dir=output_dir('carbon','chromium')
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True,args=['--disable-gpu','--disable-accelerated-2d-canvas'])
    page=b.new_page(viewport={'width':1140,'height':860})
    errors=[]
    page.on('pageerror',lambda ex: errors.append(str(ex)))
    page.goto((reports('carbon',CARBON)/'demo.html').resolve().as_uri())
    page.locator('#diskSample').click(timeout=60000)
    page.locator('#diskNote').filter(has_text="8,187").wait_for(timeout=60000)
    print(page.locator('#diskLabel').inner_text())
    page.locator('#diskReset').click()
    page.locator('#diskFill').click(timeout=90000)
    page.locator('#diskNote').filter(has_text="fsck returned OK").wait_for(timeout=90000)
    assert '352 / 352' in page.locator('#diskLabel').inner_text()
    print(page.locator('#diskLabel').inner_text())
    page.locator('main > section').first.screenshot(path=run_dir/'filled.png')
    page.locator('#diskFree').click()
    assert '341 / 352' in page.locator('#diskLabel').inner_text()
    print(page.locator('#diskLabel').inner_text())
    page.locator('#diskReset').click()
    page.locator('summary').filter(has_text='Try the three-page').click()
    for loads in [3,0]:
        page.locator('#rr').click(timeout=30000)
        page.locator('#cache').filter(has_text=f'{loads} catalogue loads').wait_for(timeout=90000)
        assert page.locator('#log canvas').nth(2).get_attribute('aria-label')=='1:amber'
        print(page.locator('#cache').inner_text())
        page.locator('#cache').screenshot(path=run_dir/f'cache{loads}.png')
    page.locator('#reset').click()
    for button,faults,result in [('pageOne',2,'16 16 144'),('pageTwo',4,'16 16 96')]:
        page.locator('#'+button).click()
        page.locator('#rr').click()
        page.locator('#cache').filter(has_text=f'{faults} page switches').wait_for(timeout=90000)
        print(page.locator('#cache').inner_text())
        assert page.locator('#log canvas').nth(2).get_attribute('aria-label')==result
        page.locator('#cache').screenshot(path=run_dir/f'{button}.png')
    page.locator('#joinFields').click()
    page.locator('#rr').click(timeout=30000)
    page.get_by_text('Joined 16 colours below',exact=False).wait_for(timeout=90000)
    print(page.locator('#pipelineResult').inner_text())
    assert '2 initial loads' in page.locator('#cache').inner_text()
    assert page.locator('#log canvas').nth(2).get_attribute('aria-label')=='AMBER,CORAL,OLIVE,AZURE,AMBER,CO'
    page.wait_for_timeout(600)
    page.locator('#log').screenshot(path=run_dir/'browser.png')
    page.locator('#numberFields').click()
    page.locator('#rr').click()
    page.get_by_text('Job complete. Change the stages',exact=False).wait_for(timeout=30000)
    print(page.locator('#pipelineResult').inner_text())
    assert '1 hit' in page.locator('#cache').inner_text() and '1 initial load' in page.locator('#cache').inner_text()
    assert page.locator('#log canvas').nth(2).get_attribute('aria-label')=='1:AMBER'
    page.locator('#log').scroll_into_view_if_needed()
    print(page.locator('#log').evaluate('el=>[el.scrollTop,el.children[1].ariaLabel,el.children[2].ariaLabel]'))
    page.wait_for_timeout(900)
    page.locator('#log').screenshot(path=run_dir/'count.png')
    assert Path(run_dir/'browser.png').read_bytes()!=Path(run_dir/'count.png').read_bytes()
    for width in (1140,390):
        page.set_viewport_size({'width':width,'height':844})
        print(width,'overflow',page.evaluate('document.documentElement.scrollWidth - innerWidth'))
    assert not errors,errors
    print('PASS Chromium',b.version)
    b.close()
