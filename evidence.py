"""Annotated real FreeType bitmaps, not host-rendered guest text."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from render import Session
from verify import expected_pixels
from session_tests import oracle
ROOT=Path(__file__).resolve().parent
def main():
    def typ(name,n):
        try:return ImageFont.truetype(name,n)
        except OSError:return ImageFont.load_default()
    sans=typ('DejaVuSans.ttf',20);bold=typ('DejaVuSans-Bold.ttf',32);mono=typ('DejaVuSansMono.ttf',21);small=typ('DejaVuSans.ttf',17)
    W=1050;bg='#101815';fg='#ddf4e3';muted='#a4bdb0';green='#bcffcd'
    canvas=Image.new('RGB',(W,1120),bg);d=ImageDraw.Draw(canvas)
    d.text((30,22),'RISC.ttf v0.7',font=bold,fill=fg)
    d.text((30,66),'Guest-native stdin and pipelines • stock TrueType interpreter',font=sans,fill=muted)
    state=None;frames=[];version=None
    def tx(cmd,payload=b'',label=None):
        nonlocal state,version
        out,steps,want=oracle(cmd,payload,state)
        with Session(ROOT/'RISC-Font-v07.ttf') as f:im,lit,ms,ver,n=f.exchange(cmd,payload,state)
        assert n==want and lit==expected_pixels(out)
        state=n;version=ver
        if label:frames.append((cmd,label,im,ms))
    tx('writeln a FIRST');tx('writeln a SECOND')
    tx('cat a | grep FIRST',label='ROM cat and grep • stdout becomes stdin in guest RAM')
    tx('head -n 2 a | wc',label='Two stages • line, word and byte count')
    tx('cat a | grep FIRST | wc',label='Three stages • alternating 128-byte guest buffers')
    tx('grep SECOND < a > b')
    tx('cat b',label='New glyph render • result of grep SECOND < a > b persisted')
    tx('load',(ROOT/'utilities/grep.rfx').read_bytes())
    tx('cat a | exec FIRST | wc',label='Middle stage is an independently compiled RV32I RFX4 program')
    state=(ROOT/'fixtures'/'v06-session.bin').read_bytes()
    tx('cat old | wc',label='Unmodified checkpoint created by the shipped v0.6 font')
    top=110
    for command,desc,im,ms in frames:
        d.rounded_rectangle((27,top,1023,top+148),radius=12,fill='#19251e')
        d.text((45,top+10),'risc> '+command,font=mono,fill=green)
        d.text((45,top+41),desc,font=small,fill=muted)
        d.text((1005,top+11),f'{ms:.1f} ms',font=small,anchor='ra',fill=muted)
        box=im.getbbox();height=max(37,min(im.height,(box[3]+2) if box else 37))
        crop=im.crop((0,0,im.width,height))
        screen=Image.new('RGB',crop.size,'#07100b');screen.paste(green,(0,0,*crop.size),crop)
        canvas.paste(screen,(45,top+72))
        top+=160
    d.text((30,1080),'FreeType '+version+'  |  Each frame: one actual glyph render  |  No host parsing or RISC-V execution',font=small,fill=muted)
    canvas.save(ROOT.parent/'RISC-Font-v0.7-Execution-Evidence.png')
if __name__=='__main__':main()
