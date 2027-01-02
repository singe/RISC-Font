// Run the shipped HTML's editor script and worker in a fresh Node process.
// This small DOM substitute records canvas pixels. It never inspects guest state.
const fs=require('node:fs'),vm=require('node:vm'),{Worker}=require('node:worker_threads');
const html=fs.readFileSync(process.argv[2],'utf8');
const urls=new Map(), elements=new Map();
let serial=0, saved, done;
class Element {
  constructor(){
    this.children=[];this.value='';this.hidden=true;this.style={setProperty(){}};
    this.classList={add(){},remove(){},toggle(){}};
  }
  get childElementCount(){return this.children.length}
  replaceChildren(){this.children=[]}
  append(...nodes){for(const n of nodes){n.parent=this;this.children.push(n)}}
  insertBefore(fragment,at){
    for(const child of fragment.children)child.parent=this;
    this.children.splice(at?this.children.indexOf(at):this.children.length,0,...fragment.children)
  }
  remove(){this.parent.children.splice(this.parent.children.indexOf(this),1)}
  getContext(){return {putImageData:im=>{this.pixels=im.data.slice()}}}
  setSelectionRange(a,b){this.selectionStart=a;this.selectionEnd=b}
  focus(){document.activeElement=this}
  click(){if(this.download)saved=urls.get(this.href);else this.onclick()}
}
function get(id){if(!elements.has(id))elements.set(id,new Element);return elements.get(id)}
const document={getElementById:get,createElement:()=>new Element,createDocumentFragment:()=>new Element,
  addEventListener(){},hidden:true,dispatchEvent(){done()}};
get('assets').textContent=html.split('<script type="application/json" id="assets">')[1].split('</script>')[0];
const workers=new Set();
class WebWorker {
  constructor(url){
    this.ready=urls.get(url).text().then(code=>{
      const worker=new Worker(`const {parentPort}=require('node:worker_threads');
        const postMessage=(m,t)=>parentPort.postMessage(m,t);let onmessage;
        ${code}
        parentPort.on('message',data=>onmessage({data}));`,{eval:true});
      workers.add(worker);
      worker.once('exit',()=>workers.delete(worker));
      worker.on('message',data=>{if(data.error)throw Error(data.error);this.onmessage({data})});
      worker.on('error',err=>{throw err});return worker
    })
  }
  postMessage(data){this.ready.then(w=>w.postMessage(data))}
  terminate(){this.ready.then(w=>w.terminate())}
}
const env={document,window:{addEventListener(){}},Blob,atob,Worker:WebWorker,performance,confirm:()=>true,
  URL:{createObjectURL(b){urls.set(++serial,b);return serial},revokeObjectURL(i){urls.delete(i)}},
  setTimeout,clearTimeout,CustomEvent,TextDecoder,ImageData:class{constructor(data){this.data=data}}};
function ready(){return new Promise(r=>done=r)}
async function command({open,insert,rows,save,start=1}){
  if(open){
    const loaded=ready();
    await get('file').onchange({target:{files:[new Blob([open])]}});
    await loaded;
  }
  if(insert){
    const e=get('edit'),start=e.selectionStart,painted=ready(),began=performance.now();
    e.value=e.value.slice(0,start)+insert+e.value.slice(e.selectionEnd);
    e.setSelectionRange(start+insert.length,start+insert.length);
    e.oninput();await painted;return performance.now()-began;
  }
  if(rows){
    const a=get('lines').children.slice(start,rows+start);
    return Array.from({length:rows*224},(_,j)=>{
      let mask=0;
      const pixels=a[Math.floor(j/224)].pixels;
      for(let k=0;k<5;k++)if(pixels?.[((5+(j%7)*4)*840+Math.floor(j/7)%32*24+k*4+2)*4+3]>128)mask+=16>>k;
      return mask
    })
  }
  if(save){get('save').click();return saved.text()}
  return true
}
(async()=>{
  const initial=ready();
  vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],env);
  await initial;
  for await(const line of require('node:readline').createInterface({input:process.stdin})){
    console.log(JSON.stringify(await command(JSON.parse(line))))
  }
  // Close the active WASM renderer before tearing down the Node runtime.
  await Promise.all([...workers].map(worker=>worker.terminate()))
})().catch(err=>{console.error(err);process.exit(1)})
