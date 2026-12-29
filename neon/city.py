"""Generate a static, pixel-aligned city illustration for the page header."""
from random import Random
def skyline():
 r=Random(114)
 a=['''<svg viewBox="0 0 1200 184" preserveAspectRatio="xMaxYMax slice" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">
 <defs>
 <linearGradient id="sun" x2="0" y2="1"><stop stop-color="#fff2ac"/><stop offset=".3" stop-color="#ff987d"/><stop offset=".7" stop-color="#ff46a5"/><stop offset="1" stop-color="#e027f9"/></linearGradient>
 <radialGradient id="glow"><stop stop-color="#fb3686" stop-opacity=".74"/><stop offset=".38" stop-color="#b02db4" stop-opacity=".52"/><stop offset=".75" stop-color="#522ea3" stop-opacity=".34"/><stop offset="1" stop-color="#321570" stop-opacity="0"/></radialGradient>
 <linearGradient id="dim"><stop offset=".2" stop-color="#0a0c19"/><stop offset=".57" stop-color="#0a0c19" stop-opacity="0"/></linearGradient>
 <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#0b0d20"/><stop offset=".44" stop-color="#21164c"/><stop offset=".72" stop-color="#953282"/><stop offset="1" stop-color="#141631"/></linearGradient>
 <clipPath id="sunmask"><circle cx="896" cy="94" r="65"/></clipPath></defs>
 <path fill="url(#sky)" d="M0 0H1200V184H0Z"/>
 <ellipse cx="897" cy="109" rx="418" ry="212" fill="url(#glow)"/>''']
 def rect(x,y,w,h,c):
  a.append(f'<path d="M{x} {y}h{w}v{h}h-{w}Z" fill="{c}"/>')
 for i in range(115):
  x,y=r.randrange(386,1200),r.randrange(2,107)
  rect(x,y,1,1,r.choice(['#ffffff','#68f0ff','#b58bea']))
  if i%17==0:
   rect(x-2,y,5,1,'#efbdff');rect(x,y-2,1,5,'#efbdff')
 a.append('<g clip-path="url(#sunmask)" fill="url(#sun)"><path d="M820 19h152v44H820Z'+''.join(f'M820 {y}h152v{h}H820Z' for y,h in [(64,8),(74,7),(83,7),(93,6),(102,6),(112,5),(122,4),(132,3),(142,2)])+'"/></g>')
 for x,y,w in [(700,62,102),(757,60,57),(772,66,38),(953,53,88),(985,50,75),(992,57,81),(800,102,66),(929,89,76),(939,85,60)]:
  rect(x,y,w,1,'#fe9adb')
 for j in range(2):
  pts=[(420,132),(680,83+j*18),(733,103),(795,80+j*12),(877,134),(925,110+j*12),(938,117+j*11),(996,72+j*17),(1077,103),(1200,68)]
  path='M420 158'
  for (x,y),(u,v) in zip(pts,pts[1:]):
   for k in range(x,u,4):
    h=round(y+(v-y)*(k-x)/(u-x))+r.randrange(-3,4)
    path+=f'H{k}V{h}'
  a.append(f'<path fill="{["#672d91","#362166"][j]}" d="{path}V159Z"/>')
 for j in range(3):
  x=436
  while x<1200:
   w=r.randrange(11,29)+j*4
   h=int(r.uniform(.34,1)*(16+min(110,abs(892-x)*.54))*(.56+j*.23))
   y=147-h
   col=['#452474','#241951','#0b0e28'][j]
   lit=r.choice(['#7963d9','#d848c0','#9161ff','#32cffa','#4359bc'])
   rect(x,y,w,h,col)
   if r.randrange(3):rect(x+4,y-5,w//2,5,col)
   if r.randrange(3)==0:
    rect(x+6,y-17,1,16,col);rect(x+6,y-18,2,2,'#ff529f')
   rect(x if x>896 else x+w-1,y,1,h,lit)
   for yy in range(y+5,144,6):
    if r.randrange(4)==1:rect(x+3,yy,w-6,1,lit)
    else:
     for xx in range(x+4,x+w-3,5):
      if r.randrange(6)==0:rect(xx,yy,2,2,lit)
   x+=w+r.randrange(1,6)
 for x,y,c in [(701,56,'#2addef'),(1065,40,'#fe42bc'),(1138,67,'#49deff'),(598,80,'#fa41a4')]:
  rect(x,y,28,148-y,'#090e25');rect(x+4,y-8,17,9,'#090e25')
  rect(x+9,y-31,2,30,'#090e25');rect(x+9,y-32,2,3,c);rect(x+19,y-17,1,17,c)
  rect(x+25,y+1,2,56,c)
  for k in range(y+4,141,5):rect(x+3,k,15,2,c if k%4==0 else '#373681')
 rect(400,146,810,39,'#0b0e27')
 for k in range(-13,12):
  a.append(f'<path stroke="#6637ae" stroke-width=".8" d="M{891+k*25} 146l{k*60} 38"/>')
 for y in (146,148,151,155,162,172,183):rect(409,y,793,1,'#573399')
 rect(411,146,789,1,'#e248bd')
 rect(0,0,1200,184,'url(#dim)')
 return ''.join(a)+'</svg>'
