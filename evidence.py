"""Compose an evidence sheet from actual FreeType-rasterized screen glyphs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from render import run
from verify import expected_pixels,native
cases=[
    ('programs;run fib 8','Catalogue + separately linked Fibonacci'),
    ('run calc 2-7;status','Guest return value and arithmetic'),
    ('write a HELLO;run wc a;echo BACK','RAM file read and return to monitor'),
    ('write a HI;run cp a b;cat b;ls;status','App mutates guest file state; shell reads it'),
]
regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(p,size):return ImageFont.truetype(p,size)
canvas=Image.new('RGB',(1260,1195),'#101916');draw=ImageDraw.Draw(canvas)
draw.text((38,26),'RISC.ttf / v0.3',font=font(bold,37),fill='#beffd1')
draw.text((40,81),'Stock FreeType 2.13.3  |  Independent RV32I programs in a font',font=font(regular,21),fill='#a0b6a8')
for i,(cmd,label) in enumerate(cases):
    y=130+i*259
    bm,lit,ms,v=run(cmd,px=48)
    output,steps=native(cmd);assert lit==expected_pixels(output)
    draw.rounded_rectangle((30,y,1230,y+242),radius=12,fill='#1b2921',outline='#395344')
    draw.text((48,y+13),label,font=font(regular,20),fill='#cdedda')
    draw.text((48,y+45),'$ '+cmd,font=font(mono,18),fill='#8ebca2')
    draw.rounded_rectangle((48,y+78,1212,y+238),radius=6,fill='#07140b')
    # No text is redrawn in the screen region. The bitmap is a stencil.
    fg=Image.new('RGB',bm.size,'#b7ffcb');canvas.paste(fg,(63,y+81),bm)
draw.text((40,1171),'Green pixel output: actual hinted glyph bitmaps. Surrounding captions are annotations.',font=font(regular,15),fill='#a0b6a8')
canvas.save('execution-evidence.png')
