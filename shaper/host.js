// Minimal shaping ABI harness. No command parsing, emulation or filtering here.
function loadFont(bytes) {
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.length);
  const tables={};
  for(let j=0;j<view.getUint16(4);j++){
    const p=12+j*16, off=view.getUint32(p+8);
    tables[String.fromCharCode(...bytes.slice(p,p+4))]=bytes.slice(off,off+view.getUint32(p+12));
  }
  const metrics=new DataView(tables.hmtx.buffer,tables.hmtx.byteOffset,tables.hmtx.length);
  const count=new DataView(tables.hhea.buffer,tables.hhea.byteOffset).getUint16(34);
  let input, glyphs, words, ram;
  const info=0x19000, pos=0x1c000;
  const env={
    buffer_copy_contents(token,ptr){
      if(input.length>512)return 0;
      words.set([input.length,info,pos],ptr/4);
      input.forEach((c,i)=>words.set([c,1,i,0,0],info/4+i*5));
      return 1;
    },
    buffer_set_contents(token,ptr){
      const [n,src,dst]=words.slice(ptr/4,ptr/4+3);
      if(n>input.length || src!==info || dst!==pos) return 0;
      glyphs=Array.from({length:n},(_,i)=>words[src/4+i*5]);
      return 1;
    },
    buffer_contents_free(ptr){words.fill(0,ptr/4,ptr/4+3)},
    font_get_glyph_h_advance(font,gid){return metrics.getUint16(4*Math.min(gid,count-1))}
  };
  const instance=new WebAssembly.Instance(new WebAssembly.Module(tables.Wasm),{env});
  ram=new Uint8Array(instance.exports.memory.buffer);
  words=new Uint32Array(ram.buffer);
  const read=(p,n)=>String.fromCharCode(...ram.slice(p,p+n));
  return line=>{
    input=Array.from(line,c=>c.codePointAt(0));glyphs=[];
    const ok=instance.exports.shape(0,1,2,0,0);
    const steps=words[0x9000/4];
    return {ok,steps,boots:words[0x9008/4],guest:steps?read(0x5400,ram.indexOf(0,0x5400)-0x5400):'',
      stdout:read(0x9200,words[0x9004/4]),glyphs,
      display:String.fromCharCode(...glyphs.map(g=>g+31))};
  };
}
if(typeof module!=='undefined')module.exports=loadFont;
