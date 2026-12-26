"""Produce an annotated montage of real FreeType raster output (not simulated text)."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from render import Session
from verify import expected_pixels
from session_tests import oracle,sha
ROOT=Path(__file__).resolve().parent
def main():
    def typ(name,n):
        try:return ImageFont.truetype(name,n)
        except OSError:return ImageFont.load_default()
    sans=typ('DejaVuSans.ttf',20);bold=typ('DejaVuSans-Bold.ttf',30);mono=typ('DejaVuSansMono.ttf',20);small=typ('DejaVuSans.ttf',17)
    W=1030;bg='#101815';fg='#ddf4e3';muted='#a4bdb0';green='#bcffcd'
    canvas=Image.new('RGB',(W,1012),bg);d=ImageDraw.Draw(canvas)
    d.text((30,23),'RISC.ttf v0.6',font=bold,fill=fg)
    d.text((30,64),'Persistent RV32I state through TrueType glyph geometry',font=sans,fill=muted)
    state=None;frames=[];version=None
    def tx(cmd,payload=b'',label=None):
        nonlocal state,version
        out,steps,expected=oracle(cmd,payload,state)
        with Session(ROOT/'RISC-Font-v06.ttf') as f:im,lit,ms,ver,n=f.exchange(cmd,payload,state)
        assert n==expected and lit==expected_pixels(out)
        state=n;version=ver
        if label:frames.append((cmd,label,im,ms))
    tx('writeln a FIRST');tx('writeln a SECOND')
    tx('cat a',label='New face • file created in the previous two renders')
    tx('load',(ROOT/'utilities/wc.rfx').read_bytes())
    tx('exec a',label='New face • no payload supplied • loaded wc survives')
    tx('load',(ROOT/'utilities/head.rfx').read_bytes())
    tx('exec -n 1 a > b',label='New face • head output redirected into guest file b')
    tx('cat b',label='New face • redirected file persisted')
    tx('echo MORE >> b')
    tx('cat b',label='New face • guest stdout append persisted')
    top=110
    for command,desc,im,ms in frames:
        d.rounded_rectangle((27,top,1003,top+156),radius=12,fill='#19251e')
        d.text((45,top+11),'risc> '+command,font=mono,fill=green)
        d.text((45,top+41),desc,font=small,fill=muted)
        d.text((985,top+12),f'{ms:.1f} ms',font=small,anchor='ra',fill=muted)
        # Preserve the actual rendered glyph pixels; recolor only for display.
        bbox=im.getbbox()
        height=max(37,min(im.height,(bbox[3]+2) if bbox else 37))
        crop=im.crop((0,0,im.width,height))
        screen=Image.new('RGB',crop.size,'#07100b');screen.paste(green,(0,0,*crop.size),crop)
        canvas.paste(screen,(45,top+69))
        top+=169
    d.text((30,965),'FreeType '+version+'  |  2,304 bytes returned and re-imported each time  |  No transcript replay',font=small,fill=muted)
    canvas.save(ROOT.parent/'RISC-Font-v0.6-Execution-Evidence.png')
if __name__=='__main__':main()
