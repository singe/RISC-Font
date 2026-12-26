"""Rendered evidence, composed only from real native FreeType glyph bitmaps."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib
from render import run
from verify import expected_pixels,native
cases=[
 ('hello','load;exec WORLD;status','External program; guest argument and exit status'),
 ('sum','load;exec 9;status','Different program, same byte-identical font'),
 ('save','load;exec HELLO;cat note;status','Runtime program writes a guest RAM file'),
 ('read','write a DATA;load;exec a;status','Runtime program reads a guest file and returns'),
]
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(p,size):return ImageFont.truetype(p,size)
canvas=Image.new('RGB',(1260,1240),'#101916');draw=ImageDraw.Draw(canvas)
draw.text((38,26),'RISC.ttf / v0.4',font=font(bold,37),fill='#beffd1')
draw.text((40,81),'One unchanged font. Four external RV32I payloads. Stock FreeType 2.13.3.',font=font(regular,21),fill='#a0b6a8')
f=Path('RISC-Font-v04.ttf');sha=hashlib.sha256(f.read_bytes()).hexdigest()
draw.text((40,110),'Font SHA-256: '+sha[:24]+'…',font=font(mono,17),fill='#8ebca2')
for i,(n,cmd,label) in enumerate(cases):
    y=160+i*259;payload=Path(f'payloads/{n}.rfx').read_bytes()
    bm,lit,ms,v=run(cmd,px=48,payload=payload)
    output,steps=native(cmd,payload=payload);assert lit==expected_pixels(output)
    draw.rounded_rectangle((30,y,1230,y+242),radius=12,fill='#1b2921',outline='#395344')
    draw.text((48,y+13),f'{n}.rfx ({len(payload)} bytes) — {label}',font=font(regular,20),fill='#cdedda')
    draw.text((48,y+45),'$ '+cmd,font=font(mono,18),fill='#8ebca2')
    draw.rounded_rectangle((48,y+78,1212,y+238),radius=6,fill='#07140b')
    fg=Image.new('RGB',bm.size,'#b7ffcb');canvas.paste(fg,(63,y+81),bm)
assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
draw.text((40,1207),'Green pixel output: actual hinted glyph bitmaps. Captions are annotations.',font=font(regular,15),fill='#a0b6a8')
canvas.save('execution-evidence.png')
