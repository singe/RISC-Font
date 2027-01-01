/* Test only: exercise the exact embedded WASM renderer in Node, compare with
 * native render.py using the printed hashes. No production emulator code. */
const fs=require('fs'),assert=require('assert'),crypto=require('crypto'),path=require('path');
const root=path.resolve(__dirname,'..'),page=fs.readFileSync(path.join(root,'terminal/demo.html'),'utf8');
const data=id=>page.match(new RegExp('id="'+id+'"[^>]*>([\\s\\S]*?)</script>'))[1];
const font=Buffer.from(data('embeddedFont'),'base64'),wasm=Buffer.from(data('embeddedWasm'),'base64'),payloads=JSON.parse(data('embeddedPayloads'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(hash(font),hash(fs.readFileSync(path.join(root,'terminal/RISC-Font-v10.ttf'))));
const script=page.match(/<script>\s*"use strict";([\s\S]+?)const \$=id=>/)[1];
eval(script+'\nglobalThis.makeEngine=makeEngine');
(async()=>{
 const e=await makeEngine(wasm,font);let cp=null;const out=[];
 const cases=[
 ['echo RISC.TTF READY',''],['set x "HELLO WORLD"',''],['echo "$x"',''],['load args','named/args.rfx'],
 ['args "two words" "" XYZ',''],['false && echo NO || echo YES',''],["write s 'false || echo SAVED'",''],['source s',''],
 ['unload args',''],['load rcat','named/rcat.rfx'],['load rgrep','named/rgrep.rfx'],['load rwc','named/rwc.rfx'],
 ['programs',''],['writeln demo FIRST',''],['writeln demo SECOND',''],['rcat demo | rgrep FIRST | rwc',''],
 ['set x FIRST',''],['rgrep SECOND < demo > out',''],['cat out',''],['','']];
 for(const [command,name] of cases){
  const input=name?Buffer.from(payloads[name],'base64'):new Uint8Array();
  const r=e.render(command,input,cp);assert(r.checkpoint,command);cp=r.checkpoint;
  out.push({command,name,lit_sha256:hash(r.lit),checkpoint_sha256:hash(cp),raster_sha256:hash(r.bitmap),width:r.width,height:r.height});
 }
 const scriptBytes=Buffer.from('rcat demo | rgrep "$x" | rwc;false || echo DONE','ascii');
 let r=e.render('batch',scriptBytes,cp);assert(r.pending&&r.checkpoint);cp=r.checkpoint;
 out.push({command:'batch',raw_script:scriptBytes.toString('ascii'),lit_sha256:hash(r.lit),checkpoint_sha256:hash(cp),raster_sha256:hash(r.bitmap),width:r.width,height:r.height,pending:r.pending});
 for(let n=0;r.pending;n++){
  assert(n<1024);r=e.render('resume',new Uint8Array(),cp);assert(r.checkpoint);cp=r.checkpoint;
  out.push({command:'resume',name:'',lit_sha256:hash(r.lit),checkpoint_sha256:hash(cp),raster_sha256:hash(r.bitmap),width:r.width,height:r.height,pending:r.pending});
 }
 const off=e.render('echo HELLO',new Uint8Array(),null,false,true);assert.equal(off.checkpoint,null);assert.equal(off.lit.reduce((a,b)=>a+b,0),0);
 console.log(JSON.stringify({font_sha256:hash(font),freetype:e.version,cases:out,unhinted:'blank, no checkpoint'},null,2));
})().catch(e=>{console.error(e);process.exit(1)});
