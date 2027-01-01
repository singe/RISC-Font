"""Real browser file download and fresh Chromium import, no network."""
from repo_paths import CARBON, TESTS
from carbon.run_results import reports
from playwright.sync_api import sync_playwright
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
here=CARBON
with sync_playwright() as pw,TemporaryDirectory() as tmp:
    def start():
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        p=b.new_page(accept_downloads=True,viewport={'width':390,'height':844})
        p.set_default_timeout(90000)
        p.goto((reports('carbon',here)/'demo.html').as_uri())
        p.wait_for_function("!document.querySelector('#saveDisk').disabled")
        return b,p
    browser,page=start()
    page.locator('#entry').fill('echo hello > note;')
    with page.expect_download() as dl:page.locator('#saveDisk').click()
    dest=Path(tmp)/'note.rfcp.txt'
    dl.value.save_as(dest)
    browser.close()
    print('PASS real download',dest.stat().st_size)
    browser,page=start()
    page.locator('#paperFile').set_input_files(dest)
    page.wait_for_function("document.querySelector('#paperState').textContent.includes('Verified')")
    assert page.evaluate('historyRows.length')==0
    page.locator('#entry').fill('cat note;')
    assert page.evaluate('screen[1].text')=='hello'
    damaged=Path(tmp)/'damaged.txt';damaged.write_bytes(dest.read_bytes()[:-3])
    page.locator('#paperFile').set_input_files(damaged)
    page.wait_for_function("document.querySelector('#paperState').textContent.includes('unchanged')")
    assert page.evaluate('screen[1].text')=='hello'
    print('PASS new Chromium process, cat note and rejected truncation')
    page.locator('#paperFile').set_input_files(reports('carbon',here/'evidence')/'full.rfcp.txt')
    page.wait_for_function("document.querySelector('#paperState').textContent.includes('Verified')")
    page.locator('#entry').fill('df;fsck;')
    assert page.evaluate('screen.slice(0,5).map(r=>r.text)')==['$ fsck','OK','$ df','TOTAL USED FREE','67584 67584 0']
    with page.expect_download() as dl:page.locator('#saveDisk').click()
    dl.value.save_as(dest)
    assert dest.read_bytes()==(reports('carbon',here/'evidence')/'full.rfcp.txt').read_bytes()
    print('PASS byte-identical Chromium re-export of native 32-file disk')
    browser.close()
