async function instantiate(bytes){
 let e;
 const zero=(a,b)=>{const u=new Uint32Array(e.memory.buffer);u[a/4]=u[b/4]=0;return 0};
 const wasi=new Proxy({environ_get:()=>0,environ_sizes_get:zero,proc_exit:n=>{throw Error('WASI '+n)}},{get:(o,k)=>o[k]||(()=>8)});
 e=(await WebAssembly.instantiate(bytes,{wasi_snapshot_preview1:wasi})).instance.exports;
 e._initialize?.();
 return e
}
async function typesetter(font,binary,px,width){
 const e=await instantiate(binary),max=16384,addr=e.reserve(font.length);
 if(!addr)throw Error('Font allocation failed');
 new Uint8Array(e.memory.buffer,addr,font.length).set(font);
 const input=e.setup(addr,font.length,px,width,max);
 if(!input)throw Error('Could not load typeface');
 return (text,caret)=>{
  if(text.length>max)throw Error('Paragraph too long');
  const u=new Uint16Array(e.memory.buffer,input,text.length);
  for(let i=0;i<text.length;i++)u[i]=text.charCodeAt(i);
  const err=e.draw(text.length,caret);
  if(err)throw Error('Layout failed ('+err+')');
  const [p,w,h,y,rows,cx,cy,lh,cache]=new Uint32Array(e.memory.buffer,e.info(),9);
  const data=new Uint8ClampedArray(e.memory.buffer,p,rows*w*4);
  return {w,h,y,rows,cx,cy,lh,cache,data};
 }
}
