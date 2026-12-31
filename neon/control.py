"""Build a disposable test with an ordinary font and the same editor scripts."""
import os,sys,tempfile,json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from build import build
path=Path(sys.argv[1] if len(sys.argv)>1 else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
font=path.read_bytes()
sys.path.insert(0,'../carbon')
from run_results import output_dir
out=output_dir('neon','chromium',font=path)
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
    pagefile=Path(tmp)/'control.html'
    build(pagefile,font,'','A long paragraph of ordinary text. '*5,0,360,32)
    def script(f):return f.read_text().split('<script>')[-1].split('</script>')[0]
    assert script(pagefile)==script(Path('Carbon-Copy-Neon.html'))
    report={'font':path.name,'font_sha256':hashlib.sha256(font).hexdigest(),'scripts_identical':True}
    b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--disable-gpu'])
    page=b.new_page()
    page.goto(pagefile.as_uri())
    def pixels():
        return page.evaluate("""async()=>{
          while(finished!==version&&!edit.disabled)await new Promise(r=>setTimeout(r,10));
          if(edit.disabled)throw Error(statusLine.textContent);
          return [...lines.children].map(c=>{
           const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
           let n=0;for(let i=3;i<a.length;i+=4)if(a[i])n++;return n;
          })
        }""")
    assert pixels()==[0]
    page.keyboard.type('A')
    a=pixels()[0]
    assert a>0
    page.keyboard.type(' plain paragraph for testing.')
    first=pixels()
    assert len(first)>1 and min(first)>0 and first[0]>a
    page.keyboard.press('Backspace')
    assert pixels()!=first
    page.keyboard.type('.')
    assert pixels()==first
    with page.expect_download() as dl:page.click('#save')
    assert dl.value.path().read_bytes()==b'A plain paragraph for testing.'
    report['nonzero_pixels_per_line']=first
    report['edit_round_trip']=True
    (out/'control.json').write_text(json.dumps(report,indent=2))
    b.close()
    print(report)
