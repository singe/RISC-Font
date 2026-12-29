async function instantiate(bytes){
 let e;
 const zero=(a,b)=>{const u=new Uint32Array(e.memory.buffer);u[a/4]=u[b/4]=0;return 0};
 const wasi=new Proxy({environ_get:()=>0,environ_sizes_get:zero,proc_exit:n=>{throw Error('WASI '+n)}},{get:(o,k)=>o[k]||(()=>8)});
 e=(await WebAssembly.instantiate(bytes,{wasi_snapshot_preview1:wasi})).instance.exports;
 e._initialize?.();
 return e
}
async function shaper(font,binary){
 const h=await instantiate(binary), p=h.start(font.length);
 if(!p)throw Error('HarfBuzz allocation failed');
 new Uint8Array(h.memory.buffer,p,font.length).set(font);
 const input=h.setup(p,font.length);
 return s=>{
  if(s.length>4096)throw Error('Sheet too long');
  const u=new Uint16Array(h.memory.buffer,input,s.length);
  for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);
  const addr=h.shape(s.length),n=h.count();
  if(!addr||n<1059)throw Error('Incomplete HarfBuzz run');
  const info=new Uint32Array(h.memory.buffer,addr,n*5);
  const ids=new Uint32Array(n);
  for(let i=0;i<n;i++)ids[i]=info[i*5];
  return ids
 }
}
async function renderer(font,binary){
 const e=await instantiate(binary);
 const check=n=>{if(n)throw Error('FreeType '+n)};
 const view=()=>new DataView(e.memory.buffer),ptr=a=>view().getUint32(a,true);
 check(e.boot(1));
 const lib=ptr(2197532),mem=ptr(lib),addr=e.functions.get(ptr(mem+4))(mem,font.length);
 if(!addr)throw Error('FreeType allocation failed');
 new Uint8Array(e.memory.buffer,addr,font.length).set(font);
 check(e.FT_New_Memory_Face(lib,addr,font.length,0,e.coords_ptr()));
 const face=ptr(e.coords_ptr());
 check(e.FT_Set_Pixel_Sizes(face,0,40));
 const slot=ptr(face+84);
 function load(id){
  check(e.FT_Load_Glyph(face,id,128));
  return view().getUint16(slot+110,true)
 }
 let prev=new Uint32Array();
 return ids=>{
  // One prompt, completed glyphs, pad and signal, then 176 six-glyph lines.
  const run=ids.slice(1,-1058), screen=ids.slice(-1056);
  if(prev.length>run.length||!prev.every((v,i)=>run[i]===v))throw Error('History changed');
  for(let i=prev.length;i<run.length;i++){
   const n=load(run[i]);
   if(n!==32128)continue;
   if(ptr(ptr(slot+112)+4)!==1)throw Error('Command rejected');
   // A submission reader has 175 continuations. A chunk reader has none.
   // Probe by outline size, retaining the next writer if it starts a chunk.
   if(i+1===run.length)throw Error('Missing continuation');
   if(load(run[++i])!==32128)continue;
   for(let k=1;k<=175;k++){
    if(k>1&&load(run[++i])!==32128)throw Error('Invalid continuation');
    const points=ptr(slot+112);
    if(ptr(points+4)!==1)throw Error('Guest budget exceeded');
    if(ptr(points+12)>0){i+=175-k;break}
    if(k===175)throw Error('Incomplete command')
   }
  }
  prev=run;
  const bits=new Uint8Array(176*32*35);
  for(let y=0;y<176;y+=6)for(let x=0;x<4;x++){
   const n=load(screen[y*6+1+x]);
   if(!n)continue;
   if(n!==6720)throw Error('Unexpected display glyph '+n);
   const pts=ptr(slot+112),a=view();
   for(let j=0;j<1680;j++){
    const pos=pts+32*j+4,v=a.getInt32(pos,true);
    bits[((y+Math.floor(j/280))*32+x*8)*35+j%280]=v!==a.getInt32(pos+8,true)||v!==a.getInt32(pos+16,true)||v!==a.getInt32(pos+24,true)
   }
  }
  return bits
 }
}
