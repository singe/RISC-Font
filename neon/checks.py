"""Decode pixels only in the external test harness."""
from font.alphabet import rows
abc={tuple(rows(c)):chr(c) for c in range(126,31,-1)}
def read(page,n,start=1):
 pixels=page.evaluate("""([n,start])=>{
 const a=Array.from(document.querySelectorAll('canvas')).slice(start,n+start).map(c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data);
 return Array.from({length:n*32*7},(_,j)=>{
 let mask=0;
 for(let k=0;k<5;k++)if(a[Math.floor(j/224)][((5+(j%7)*4)*840+Math.floor(j/7)%32*24+k*4+2)*4+3]>128)mask+=16>>k;
 return mask
 })
 }""",[n,start])
 return [''.join(abc.get(tuple(pixels[j:j+7]),'?') for j in range(i,i+224,7)).rstrip() for i in range(0,len(pixels),224)]
def verify(page,want):
 got=read(page,len(want));assert got==want,(got,want)
def ready(page):
 return page.evaluate("""()=>new Promise((resolve,reject)=>{
 const check=()=>{
 if(edit.disabled)return reject(Error(statusLine.textContent));
 if(finished===version)return resolve(parseFloat(statusLine.textContent.split(' ')[2])*(statusLine.textContent.endsWith(' s')?1000:1));
 setTimeout(check,20)
 };check()})""")
