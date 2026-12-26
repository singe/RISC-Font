"""Montage from actual stock FreeType screen glyphs running external utilities."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib
from render import run
from verify import expected_pixels,native
cases=[
 ('wc','writeln a ONE TWO;load;exec a','Line, word, byte counts through descriptor API'),
 ('head','writeln a FIRST;writeln a SECOND;load;exec -n 1 a','Argument parsing and line selection'),
 ('stat','write a HELLO;load;exec a;status','Size and return status through guest ABI'),
 ('copy','write a HELLO;load;exec a b;cat b;status','External utility copies a guest RAM file'),
]
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(p,size):return ImageFont.truetype(p,size)
canvas=Image.new('RGB',(1320,1240),'#101916');draw=ImageDraw.Draw(canvas)
draw.text((38,26),'RISC.ttf / v0.5',font=font(bold,37),fill='#beffd1')
draw.text((40,81),'One font. Four independently compiled C utilities. Stock FreeType 2.13.3.',font=font(regular,21),fill='#a0b6a8')
f=Path('RISC-Font-v05.ttf');sha=hashlib.sha256(f.read_bytes()).hexdigest()
draw.text((40,110),'Font SHA-256: '+sha[:24]+'…',font=font(mono,17),fill='#8ebca2')
for i,(n,cmd,label) in enumerate(cases):
    y=160+i*259;payload=Path(f'utilities/{n}.rfx').read_bytes()
    bm,lit,ms,v=run(cmd,px=48,payload=payload)
    output,steps=native(cmd,payload=payload);assert lit==expected_pixels(output)
    draw.rounded_rectangle((30,y,1290,y+242),radius=12,fill='#1b2921',outline='#395344')
    draw.text((48,y+13),f'{n}.rfx ({len(payload)} bytes) — {label}',font=font(regular,20),fill='#cdedda')
    draw.text((48,y+45),'$ '+cmd,font=font(mono,18),fill='#8ebca2')
    draw.rounded_rectangle((48,y+78,1272,y+238),radius=6,fill='#07140b')
    fg=Image.new('RGB',bm.size,'#b7ffcb');canvas.paste(fg,(63,y+81),bm)
assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
draw.text((40,1207),'Green pixel output: actual hinted glyph rasterization. Captions are annotations.',font=font(regular,15),fill='#a0b6a8')
canvas.save('execution-evidence.png')
