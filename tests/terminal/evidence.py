"""Annotated real FreeType bitmaps, not host-rendered guest text."""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from terminal.render import Session
from verify import expected_pixels
from session_tests import oracle
def main():
    def typ(name,n):
        try:return ImageFont.truetype(name,n)
        except OSError:return ImageFont.load_default()
    sans=typ('DejaVuSans.ttf',20);bold=typ('DejaVuSans-Bold.ttf',32);mono=typ('DejaVuSansMono.ttf',21);small=typ('DejaVuSans.ttf',17)
    W=1050;bg='#101815';fg='#ddf4e3';muted='#a4bdb0';green='#bcffcd'
    canvas=Image.new('RGB',(W,1390),bg);d=ImageDraw.Draw(canvas)
    d.text((30,22),'RISC.ttf v1.0',font=bold,fill=fg)
    d.text((30,66),'Guest scripting and independent programs • stock TrueType interpreter',font=sans,fill=muted)
    state=None;frames=[];version=None
    def tx(cmd,payload=b'',label=None):
        nonlocal state,version
        out,steps,want=oracle(cmd,payload,state)
        with Session(ROOT/'terminal/RISC-Font-v10.ttf') as f:im,lit,ms,ver,n=f.exchange(cmd,payload,state)
        assert n==want and lit==expected_pixels(out)
        state=n;version=ver
        if label:frames.append((cmd,label,im,ms))
    tx('set x "HELLO WORLD"')
    tx('echo "$x"',label='Persistent shell variable and quote-aware expansion')
    tx('load args',(ROOT/'userland/named/args.rfx').read_bytes())
    tx('args "two words" "" XYZ',label='Independent RV32I argv consumer, including an empty argument')
    tx('false && echo NO || echo YES',label='Guest short-circuit control flow')
    tx("write s 'false || echo SAVED'")
    tx('source s',label='Script stored in a guest file, executed by the guest')
    tx('unload args')
    tx('writeln a FIRST');tx('writeln a SECOND')
    for name in ['rcat','rgrep','rwc']:
        tx('load '+name,(ROOT/'userland/named'/f'{name}.rfx').read_bytes())
    tx('rcat a | rgrep FIRST | rwc',label='Three independent applications in one actual glyph render')
    tx('set x FIRST')
    tx('rgrep "$x" a | rwc',label='Variable expansion and two independent external stages')
    top=110
    for command,desc,im,ms in frames:
        d.rounded_rectangle((27,top,1023,top+198),radius=12,fill='#19251e')
        d.text((45,top+10),'risc> '+command,font=mono,fill=green)
        d.text((45,top+41),desc,font=small,fill=muted)
        d.text((1005,top+11),f'{ms:.1f} ms',font=small,anchor='ra',fill=muted)
        box=im.getbbox();height=max(37,min(im.height,(box[3]+2) if box else 37))
        crop=im.crop((0,0,im.width,height))
        screen=Image.new('RGB',crop.size,'#07100b');screen.paste(green,(0,0,*crop.size),crop)
        canvas.paste(screen,(45,top+72))
        top+=208
    d.text((30,1360),'FreeType '+version+'  |  Each frame: one actual glyph render  |  No host parsing or RISC-V execution',font=small,fill=muted)
    canvas.save(ROOT/'execution-evidence.png')
if __name__=='__main__':main()
