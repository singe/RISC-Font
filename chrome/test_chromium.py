"""Drive actual Chromium fields from outside the page and read screenshots.
Usage: python3 test_chromium.py /path/to/chromium-headless-shell
"""
from io import BytesIO
from pathlib import Path
import hashlib,json,os,shutil,sys,tempfile
from PIL import Image
from playwright.sync_api import sync_playwright
from build import here,build,release,commands
from alphabet import rows
from disk import DIRECTORY as D,USED

out=here/'evidence'
abc={tuple(rows(c)):chr(c) for c in range(126,31,-1)}
def read_text(png):
    im=Image.open(BytesIO(png)).convert('RGB')
    # Green terminal ink is distinct from the neutral instructions and caret.
    def lit(x,y):
        r,g,b=im.getpixel((x,y))
        return g>190 and g-r>32 and g-b>48
    origin=next(((x,y) for y in range(im.height) for x in range(im.width) if lit(x,y)),None)
    if not origin:return []
    x,y=origin
    # '$' begins at column 2 on its first row.
    x-=8
    def cell(x,y):
        glyph=tuple(sum(16>>k for k in range(5) if lit(x+1+4*k,y+1+4*r)) for r in range(7))
        return abc.get(glyph,'?')
    result=[''.join(cell(x+24*j,y+40*i) for j in range(24)).rstrip() for i in range(3)]
    while result and not result[-1]:result.pop()
    return result

def run(pw,exe,variant,initial,tests):
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)
        font=path/release.name
        if initial:build(font,initial)
        else:shutil.copyfile(release,font)
        cfg=path/'fonts.conf'
        cfg.write_text(f"""<fontconfig>
<dir>{path}</dir><dir>/usr/share/fonts/truetype/dejavu</dir>
<cachedir>{path}/cache</cachedir>
<include>{here/"99-chrome-type.conf"}</include>
</fontconfig>""")
        env=dict(os.environ,FONTCONFIG_FILE=str(cfg),FONTCONFIG_PATH=str(path))
        b=pw.chromium.launch(executable_path=exe,env=env)
        p=b.new_page(java_script_enabled=False,viewport={'width':960,'height':700})
        requests=[]
        p.on('request',lambda r:requests.append(r.url))
        url=(here/'Chrome-Type.html').as_uri()
        p.goto(url)
        field=p.locator('textarea')
        assert field.input_value()==''
        field.focus()
        stem=b.version.split('.')[0]+'-'+variant
        record=dict(version=b.version,case=variant,js=False,sha256=hashlib.sha256(font.read_bytes()).hexdigest(),results={})
        for cmd in tests:
            p.keyboard.press('Control+a')
            p.keyboard.type(cmd,delay=40)
            if cmd=='fsck':
                assert field.input_value()==cmd
                if variant=='release':p.screenshot(path=out/(stem+'-draft.png'))
            p.keyboard.type(';')
            p.wait_for_timeout(180)
            assert field.input_value()==cmd+';'
            png=p.screenshot()
            if cmd in ('fsck','df','fsck x'):(out/(stem+'-'+cmd.replace(' ','-')+'.png')).write_bytes(png)
            result=read_text(png)
            record['results'][cmd]=result
            print(b.version,variant,cmd,result,flush=True)
        if variant=='release':
            for text in ('fsc;', 'xfsck;', 'fsck'):
                p.keyboard.press('Control+a')
                p.keyboard.type(text,delay=50)
                p.wait_for_timeout(150)
                # Reject spurious second-row ink even if the draft has
                # other glyphs before the command.
                im=Image.open(BytesIO(field.screenshot())).convert('RGB')
                assert not any(g>190 and g-r>32 and g-b>48
                    for r,g,b in im.crop((0,56,im.width,130)).getdata()),text
            p.keyboard.type(';')
            assert read_text(p.screenshot())==['$ fsck','OK']
            p.keyboard.press('Control+a')
            p.keyboard.insert_text('fsck;')
            assert field.input_value()=='fsck;'
            assert read_text(p.screenshot())==['$ fsck','OK']
            record['negative_inputs']=['fsc;', 'xfsck;', 'fsck']
            record['single_insertion']=True
        assert requests==[url],requests
        b.close()
        (out/(stem+'.json')).write_text(json.dumps(record,indent=2)+'\n')
        return record['results']

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    exe=shutil.which(sys.argv[1])
    assert exe
    # One byte, one allocated block, all remaining blocks free.
    valid=[(D,97),(D+8,1),(D+12,1),(D+13,1),(USED,1)]
    # Reference block 2 instead, overlapping the first free block.
    duplicate=[(j,2 if j==D+13 else v) for j,v in valid]
    with sync_playwright() as pw:
        main=run(pw,exe,'release',[],commands)
        a=run(pw,exe,'occupied',valid,['fsck','df'])
        b=run(pw,exe,'overlap',duplicate,['fsck'])
        assert main=={
            'fsck':['$ fsck','OK'],'ls':['$ ls'],'df':['$ df','TOTAL USED FREE','67584 0 67584'],
            'true':['$ true'],'false':['$ false'],'status':['$ status','0'],
            'fsck x':['$ fsck x','ERR'],'stat a':['$ stat a','ERR'],'echo hi':['$ echo hi','hi']}
        assert main['fsck']==a['fsck']==['$ fsck','OK']
        assert b['fsck']==['$ fsck','BAD FS']
        assert main['df']==['$ df','TOTAL USED FREE','67584 0 67584']
        assert a['df']==['$ df','TOTAL USED FREE','67584 192 67392']
