'use strict';
const el=id=>document.getElementById(id), config=JSON.parse(el('assets').textContent);
const edit=el('edit'),lines=el('lines'),statusLine=el('status'),paper=el('paper');
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const font=bytes(config.font),binary=bytes(config.module);
const code=instantiate.toString()+'\n'+typesetter.toString()+'\n'+
`let layout;onmessage=async({data:d})=>{
 try{
  if(d.font)layout=await typesetter(d.font,d.binary,d.px,d.width);
  const m=layout(d.text,d.caret);
  m.data=m.data.slice();postMessage(m,[m.data.buffer]);
 }catch(e){postMessage({error:e.message})}
}`;
let active,version=0,finished=-1,dirty=false,previous='',queue=[],running=false;
function position(){return Math.max(0,edit.value.length-config.trailing)}
function locate(){
 const p=position();edit.setSelectionRange(p,p);
}
function focus(){edit.focus({preventScroll:true});locate()}
function paint({w,h,y,rows,cx,cy,lh,data},reset){
 if(reset)lines.replaceChildren();
 const first=y/lh,end=first+rows/lh;
 let change=h/lh-lines.childElementCount;
 while(change<0){lines.children[first].remove();change++}
 const fragment=document.createDocumentFragment();
 for(let i=0;i<change;i++){
  const c=document.createElement('canvas');c.width=w;c.height=lh;fragment.append(c)
 }
 if(change)lines.insertBefore(fragment,lines.children[first]||null);
 const size=w*lh*4;
 for(let i=first;i<end;i++){
  const offset=(i-first)*size;
  const image=new ImageData(data.subarray(offset,offset+size),w,lh);
  lines.children[i].getContext('2d').putImageData(image,0,0)
 }
 Object.assign(el('caret').style,{left:100*cx/w+'%',top:100*cy/h+'%',height:100*lh/h+'%'});
 if(reset)el('view').scrollTop=0;
 el('caret').scrollIntoView({block:'nearest',inline:'nearest'});
}
function enqueue(reset){
 const text=edit.value;
 queue.push({reset,text,caret:position(),id:++version,t:performance.now()});
 previous=text;el('save').disabled=true;
 next()
}
function next(){
 if(running||!queue.length)return;
 running=true;
 const {text,caret,reset,id,t}=queue.shift();
 if(reset){
  active?.terminate();
  const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
  active=new Worker(url);URL.revokeObjectURL(url)
 }
 const timer=setTimeout(()=>statusLine.textContent='Rendering…',120);
 function fail(msg){clearTimeout(timer);active.terminate();running=false;queue=[];edit.disabled=true;statusLine.textContent=msg}
 active.onerror=e=>fail(e.message);
 active.onmessage=({data:m})=>{
  if(m.error)return fail(m.error);
  clearTimeout(timer);
  paint(m,reset);
  finished=id;running=false;
  el('stats').textContent=text.length+' characters · '+m.h/m.lh+' lines';
  statusLine.textContent='Rendered in '+(performance.now()-t).toFixed(1)+' ms';
  el('save').disabled=queue.length>0;
  document.dispatchEvent(new CustomEvent('rendered',{detail:id}));
  next()
 };
 active.postMessage(reset?{text,caret,font,binary,px:config.px,width:config.width}:{text,caret})
}
function openText(text){
 if(text.length>16384||/[\r\n]/.test(text)||!text.startsWith(config.prefix)||!text.endsWith(config.suffix)){
  statusLine.textContent='Incompatible paragraph';return
 }
 if(dirty&&!confirm('Discard unsaved edits?'))return;
 active?.terminate();queue=[];running=false;dirty=false;
 edit.disabled=false;edit.value=text;focus();enqueue(true)
}
edit.onbeforeinput=e=>{
 locate();
 if(e.inputType==='deleteContentBackward'&&position()>config.prefix.length)return;
 if(!['insertText','insertFromPaste','insertCompositionText'].includes(e.inputType))e.preventDefault()
};
edit.oninput=()=>{
 const s=edit.value;
 if(!s.startsWith(config.prefix)||!s.endsWith(config.suffix)||s.length>16384||/[\r\n]/.test(s)){
  edit.value=previous;locate();statusLine.textContent='Edit outside paragraph limits';return
 }
 const append=s.slice(0,position()).startsWith(previous.slice(0,previous.length-config.trailing));
 dirty=true;locate();enqueue(!append)
};
edit.onkeydown=e=>{if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End','Enter','Delete'].includes(e.key))e.preventDefault()};
el('view').onclick=focus;
el('open').onclick=()=>el('file').click();
el('file').onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return;
 try{if(f.size>65536)throw Error('File too large');openText(new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()))}
 catch(error){statusLine.textContent=error.message}
};
el('fresh').onclick=()=>openText(config.blank);
el('example').onclick=()=>openText(config.example);
el('save').onclick=()=>{
 const a=document.createElement('a');a.download='Document.txt';
 a.href=URL.createObjectURL(new Blob([edit.value],{type:'text/plain;charset=utf-8'}));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);dirty=false;focus()
};
paper.style.width=config.width+'px';openText(config.blank);
