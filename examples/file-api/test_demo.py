"""Test the shipped example via its actual menu item."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/p) for p in ('neon','carbon','')]
from checks import ready,verify
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
    page=browser.new_page()
    page.on('dialog',lambda d:d.accept())
    page.goto((root/'neon/Carbon-Copy-Neon.html').as_uri())
    ready(page)
    page.locator('.item',has_text='C filesystem ABI').click()
    ready(page)
    verify(page,['$ ./relay note','/tmp/note bytes 13'])
    page.keyboard.insert_text('cat /tmp/note;')
    ready(page)
    verify(page,['$ cat /tmp/note','Hello from C'])
    browser.close()
    print('PASS C filesystem ABI example')
