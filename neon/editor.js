'use strict';
const el=id=>document.getElementById(id), config=JSON.parse(el('assets').textContent);
const edit=el('edit'),lines=el('lines'),statusLine=el('status'),paper=el('paper');
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const font=bytes(config.font),binary=bytes(config.module);
const code=instantiate.toString()+'\n'+typesetter.toString()+'\n'+
`let layout;onmessage=async({data:d})=>{
 try{
  if(d.font)layout=await typesetter(d.font,d.binary,d.px,d.width);
  const start=performance.now();
  const m=layout(d.text,d.caret);
  m.layoutMs=performance.now()-start;
  // Recycle one dirty rectangle. WASM memory itself is never detached.
  if(d.buffer && d.buffer.byteLength===m.data.byteLength){
   const pixels=new Uint8ClampedArray(d.buffer);
   pixels.set(m.data);m.data=pixels
  }else m.data=m.data.slice();
  postMessage(m,[m.data.buffer]);
 }catch(e){postMessage({error:e.message})}
}`;
let spare,lastRender;
let active,version=0,finished=-1,dirty=false,previous='',queue=[],running=false;
let cursor=0,which=-1,zoom=100,timer,recall=-1,priorDraft='',fileName='Prompts.txt';
const sep=config.separator,firstChar=config.prefix.length;
function position(){return Math.max(0,edit.value.length-config.trailing)}
function body(){return edit.value.slice(firstChar,position())}
function start(){return sep?firstChar+body().lastIndexOf(sep)+sep.length:firstChar}
function draft(){return edit.value.slice(start(),position())}
function historyList(){return sep?body().split(sep).slice(0,-1):[]}
function locate(){
 if(edit.selectionStart!==cursor||edit.selectionEnd!==cursor)edit.setSelectionRange(cursor,cursor)
}
function focus(){if(!el('source').hidden)toggleSource();edit.focus({preventScroll:true});locate()}
function note(s){statusLine.textContent=s}
function usage(text){
 if(!sep)return text.length;
 const v=text.slice(firstChar,text.length-config.trailing);
 if(/[^ -~]/.test(v))throw Error('Use printable ASCII');
 const parts=v.split(sep);
 if(parts.slice(0,-1).includes(''))throw Error('Empty command');
 if(parts.some(x=>x.length>config.limit))throw Error('Line too long');
 const used=parts.reduce((a,b)=>a+Math.ceil(b.length/config.chunk),0);
 if(used>config.units)throw Error('Sheet full · save and start new');
 return used
}
function paint({w,h,y,rows,cx,cy,lh,data},reset){
 if(reset)lines.replaceChildren();
 const first=y/lh,end=first+rows/lh;
 let change=h/lh-lines.childElementCount;
 while(change<0){lines.children[first].remove();change++}
 const fragment=change?document.createDocumentFragment():null;
 for(let i=0;i<change;i++){
  const c=document.createElement('canvas');c.width=w;c.height=lh;fragment.append(c)
 }
 if(change)lines.insertBefore(fragment,lines.children[first]||null);
 const size=w*lh*4;
 for(let i=first;i<end;i++){
  const offset=(i-first)*size;
  // Empty rows still participate in layout. A new transparent canvas
  // needs no backing store until the typesetter gives it visible pixels.
  if(reset){
   let j=offset+3;
   while(j<offset+size&&!data[j])j+=4;
   if(j>=offset+size)continue
  }
  const image=new ImageData(data.subarray(offset,offset+size),w,lh);
  lines.children[i].getContext('2d').putImageData(image,0,0)
 }
 Object.assign(el('caret').style,{left:100*cx/w+'%',top:100*cy/h+'%',height:100*lh/h+'%'});
 if(reset)el('view').scrollTop=0;
 paper.classList.toggle('mid',cursor<position());
}
function reveal(){
 const view=el('view'),c=el('caret'),left=c.offsetLeft,top=c.offsetTop;
 if(left<view.scrollLeft||left+45>view.scrollLeft+view.clientWidth)view.scrollLeft=Math.max(0,left-view.clientWidth*.65);
 if(top<view.scrollTop||top+65>view.scrollTop+view.clientHeight)view.scrollTop=Math.max(0,top-view.clientHeight*.3)
}
function enqueue(reset=false){
 const text=edit.value;
 queue.push({reset,text,caret:cursor,id:++version,t:performance.now()});
 previous=text;el('save').disabled=true;next()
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
 timer=setTimeout(()=>{el('studio').classList.add('busy');note(reset?'Opening document…':'Rendering…')},140);
 function fail(msg){clearTimeout(timer);active.terminate();running=false;queue=[];edit.disabled=true;note(msg);el('studio').classList.remove('busy')}
 active.onerror=e=>fail(e.message);
 const worker=active;
 active.onmessage=async({data:m})=>{
  if(m.error)return fail(m.error);
  clearTimeout(timer);
  const received=performance.now();
  paint(m,reset);
  if(m.rows<=m.lh*4)spare=m.data.buffer;
  const large=reset||m.rows>m.lh*8;
  if(large&&document.activeElement===edit)reveal();
  // Include full-page repaints after opening or pasting before signalling
  // readiness. A background tab may have its animation frames suspended.
  if(large&&!document.hidden){
   await new Promise(resolve=>{
    const fallback=setTimeout(resolve,150);
    requestAnimationFrame(()=>requestAnimationFrame(()=>{clearTimeout(fallback);resolve()}))
   });
   if(worker!==active)return
  }
  finished=id;running=false;
  const elapsed=performance.now()-t;
  el('studio').classList.remove('busy');
  const stats=sep?usage(text)+' / '+config.units+' slots  ·  UTF-8':text.length+' characters';
  if(el('stats').textContent!==stats)el('stats').textContent=stats;
  note('Ready · '+(elapsed>1000?(elapsed/1000).toFixed(2)+' s':elapsed.toFixed(1)+' ms'));
  el('save').disabled=queue.length>0;
  // Read geometry once, after all DOM writes for an ordinary edit.
  if(!large&&document.activeElement===edit)reveal();
  lastRender={sent,received,layout:m.layoutMs,rows:m.rows/m.lh};
  document.dispatchEvent(new CustomEvent('rendered',{detail:id}));next()
 };
 const buffer=reset?null:spare;
 spare=null;
 const sent=performance.now();
 active.postMessage(reset?{text,caret,font,binary,px:config.px,width:config.width}:{text,caret,buffer},
                    buffer?[buffer]:[])
}
function openText(text,title='Prompts.txt',index=-1){
 if(text.length>16384||/[\r\n]/.test(text)||!text.startsWith(config.prefix)||!text.endsWith(config.suffix)){
  note('Incompatible document');return
 }
 try{usage(text)}catch(e){return note(e.message)}
 if(dirty&&!confirm('Replace this document and discard unsaved edits?'))return;
 active?.terminate();clearTimeout(timer);queue=[];running=false;dirty=false;
 which=index;recall=-1;fileName=title;el('name').textContent=title;el('dot').hidden=true;
 edit.disabled=false;edit.value=text;cursor=position();
 if(!el('source').hidden)toggleSource();
 focus();enqueue(true);showGuide()
}
function update(){
 const s=edit.value;
 try{
  if(s.length>16384||!s.startsWith(config.prefix)||!s.endsWith(config.suffix)||/[\r\n]/.test(s))throw Error('Paste one line at a time');
  usage(s)
 }catch(e){edit.value=previous;cursor=Math.min(position(),cursor);locate();note(e.message);return}
 cursor=Math.min(position(),Math.max(edit.selectionEnd,start()));locate();
 if(!dirty){dirty=true;el('dot').hidden=false}
 enqueue()
}
function replace(a,b,s){
 edit.setRangeText(s,a,b,'end');update()
}
function suggest(s){
 if(draft()&&draft()!==s&&!confirm('Replace your current draft?'))return;
 focus();recall=-1;replace(start(),position(),s);el('view').scrollIntoView({block:'nearest'})
}
function submit(){
 focus();
 if(!draft())return note('Type a command first');
 recall=-1;replace(position(),position(),sep)
}
edit.onbeforeinput=e=>{
 locate();
 if(e.inputType==='deleteContentBackward'&&cursor>start())return;
 if(e.inputType==='deleteContentForward'&&cursor<position())return;
 if(!['insertText','insertFromPaste','insertCompositionText'].includes(e.inputType))e.preventDefault()
};
edit.oninput=()=>{recall=-1;update()};
edit.onkeydown=e=>{
 const k=e.key;
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 if(k==='Enter'){
  e.preventDefault();
  if(el('shortcut').checked)submit();else note('End the command with '+sep+' to run it');return
 }
 if(k===sep&&cursor!==position()){e.preventDefault();submit();return}
 if(['ArrowLeft','ArrowRight','Home','End'].includes(k)){
  e.preventDefault();
  cursor=k==='Home'?start():k==='End'?position():Math.min(position(),Math.max(start(),cursor+(k==='ArrowLeft'?-1:1)));
  locate();enqueue();return
 }
 if(k==='ArrowUp'||k==='ArrowDown'){
  e.preventDefault();const hist=historyList().reverse();
  if(!hist.length)return;
  if(recall===-1)priorDraft=draft();
  recall=Math.min(hist.length-1,Math.max(-1,recall+(k==='ArrowUp'?1:-1)));
  replace(start(),position(),recall<0?priorDraft:hist[recall]);return
 }
};
el('view').onclick=()=>{focus();reveal()};
el('send').onclick=submit;
el('shortcut').onchange=()=>{
 el('enterHint').textContent=el('shortcut').checked?'Enter types ; too.':'Enter is off.';
 focus()
};
el('open').onclick=()=>el('file').click();
el('file').onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return;
 try{if(f.size>65536)throw Error('File too large');openText(new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()),f.name)}
 catch(error){note(error.message)}
};
el('fresh').onclick=()=>openText(config.blank);
function download(name,data,type='text/plain;charset=utf-8'){
 const a=document.createElement('a');a.download=name;
 a.href=URL.createObjectURL(new Blob([data],{type}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
el('save').onclick=()=>{
 if(sep&&draft())return note('Finish the command before saving');
 download(fileName==='Prompts.txt'?'Document.txt':fileName,edit.value);
 dirty=false;el('dot').hidden=true;if(el('source').hidden)focus()
};
el('getfont').onclick=()=>download('RISCFont-v1.50.1.ttf',font,'font/ttf');
el('blank').onclick=()=>download('Prompts.txt',config.blank);
function toggleSource(){
 const show=el('source').hidden;
 el('source').hidden=!show;el('view').hidden=show;el('inspect').setAttribute('aria-pressed',show);
 el('inspect').lastChild.textContent=show?'Shell':'Source';
 if(show)el('raw').textContent=edit.value;else focus()
}
el('inspect').onclick=toggleSource;
function resize(delta){
 zoom=Math.min(180,Math.max(60,zoom+delta));
 paper.style.maxWidth='none';paper.style.width=zoom+'%';el('scale').textContent=zoom+'%';
 if(el('source').hidden){focus();reveal()}
}
el('plus').onclick=()=>resize(10);el('minus').onclick=()=>resize(-10);
el('wide').onclick=()=>{
 const on=document.body.classList.toggle('focused');el('wide').setAttribute('aria-pressed',on);
 if(el('source').hidden)focus()
};
for(const id of ['help','about'])el(id).onclick=()=>{
 el('manual').hidden=id!=='help';el('architecture').hidden=id!=='about';el('modal').showModal();el('modal').scrollTop=0
};
el('close').onclick=()=>el('modal').close();
el('modal').onclose=()=>{if(el('source').hidden)focus()};
document.addEventListener('keydown',e=>{
 if(el('modal').open)return;
 if(e.key==='Escape'){
  if(!el('source').hidden)toggleSource();
  else if(document.body.classList.contains('focused'))el('wide').click();
  else focus()
 }
 if(e.ctrlKey||e.metaKey){
  if(e.key.toLowerCase()==='s'){e.preventDefault();el('save').click()}
  if(e.key.toLowerCase()==='o'){e.preventDefault();el('open').click()}
 }
});
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=true}});
const icons=['term','folder','chip','pipe','term','folder','chip','chip','pipe','chip','disk','pipe','disk','disk'],tones=['#5efada','#ff7cc9','#afa1ff','#66c8ff','#5efada','#ff7cc9','#afa1ff','#afa1ff','#66c8ff','#afa1ff','#5efada','#66c8ff','#5efada','#ffb478'];
function openDemo(i){const d=config.demos[i];openText(d.text,d.name.replaceAll(' ','-')+'.txt',i)}
config.demos.forEach((d,i)=>{
 const b=document.createElement('button');b.className='item';b.style.setProperty('--tone',tones[i%tones.length]);
 b.innerHTML='<svg><use href="#'+icons[i%icons.length]+'"/></svg><span>'+d.name+'<small>'+d.desc+'</small></span><b>›</b>';
 b.onclick=()=>{openDemo(i);el('view').scrollIntoView({block:'nearest'})};
 if(d.text===config.example)b.id='example';el('list').append(b)
});
function showGuide(){
 const d=config.demos[which]||config.initial;
 if(!d)return;
 el('tip').textContent=d.tip;el('snippet').textContent=d.tryit;
 el('insert').onclick=()=>suggest(d.tryit);
 [...el('list').children].forEach((b,i)=>b.classList.toggle('active',i===which))
}
function tab(ref){
 el('examples').hidden=ref;el('reference').hidden=!ref;
 el('samples').setAttribute('aria-pressed',!ref);el('commands').setAttribute('aria-pressed',ref);
 if(ref)el('search').focus();else focus()
}
el('samples').onclick=()=>tab(false);el('commands').onclick=()=>tab(true);
function search(){
 const root=el('entries'),term=el('search').value.toLowerCase();root.replaceChildren();
 for(const [title,items] of Object.entries(config.catalog)){
  const matches=items.filter(([s,d])=>(title+' '+s+' '+d).toLowerCase().includes(term));
  if(!matches.length)continue;
  const h=document.createElement('div');h.className='label';h.textContent=title;root.append(h);
  for(const [s,d] of matches){
   const b=document.createElement('button'),cmd=document.createElement('code'),info=document.createElement('small');
   cmd.textContent=s;info.textContent=d;b.append(cmd,info);b.onclick=()=>suggest(s);root.append(b)
  }
 }
 if(!root.childElementCount)root.textContent='No matches. Try a shorter search.'
}
el('search').oninput=search;search();
if(config.demos.length)openDemo(0);else openText(config.blank)
