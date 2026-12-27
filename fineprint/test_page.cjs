// Exercise the literal inline script, using minimal DOM and canvas stand-ins.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
process.chdir(__dirname);
const page=fs.readFileSync('demo.html','utf8');
class Element{
 constructor(){this.children=[];this.clientHeight=360;this.offsetHeight=40;this.scrollTop=0;this.classList={toggle(){}};this.value='';this.dataset={}}
 append(...a){a[0].offsetTop=this.children.length*40;this.children.push(...a)}
 replaceChildren(...a){this.children=a}
 get firstElementChild(){return this.children[0]}
 setAttribute(){}
 focus(){}
 getContext(){
  this.marks=new Set();
  return {fillRect:(x,y,w,h)=>{if(w===3.2)this.marks.add(x+','+y)}}
 }
}
const elements=Object.fromEntries([...page.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
const buttons=[...page.matchAll(/data-op="([^"]+)"/g)].map(m=>Object.assign(new Element(),{dataset:{op:m[1]}}));
const document={getElementById:k=>elements[k],createElement:()=>new Element(),querySelectorAll:q=>q==='button'?[...buttons,elements.run,elements.replay,elements.copy,elements.reset,elements.example]:buttons};
const context=vm.createContext({document,URL,Blob,atob,WebAssembly,console});
const run=s=>vm.runInContext(s,context);
const submit=()=>elements.cmd.onsubmit({preventDefault(){}});
const values=()=>Array.from(run('historyRows.map(r=>r.text)'));
(async()=>{
 await run(page.split('<script>')[1].split('</script>')[0]);
 assert(run('ready'),elements.note.textContent);
 assert.deepEqual(Buffer.from(run('font')),fs.readFileSync('FinePrint112.ttf'));
 assert.equal(run("prompts.join('\\n')"),fs.readFileSync('Prompts.txt','utf8'));
 elements.entry.value='echo silent';elements.entry.oninput();
 assert.equal(values().length,0);
 elements.entry.value+=';';elements.entry.oninput();
 assert.deepEqual(values(),['SILENT']);
 elements.toggle.onclick();assert(elements.log.hidden);
 assert(elements.source.textContent.startsWith('U+E000   echo silent;'));
 elements.toggle.onclick();await elements.reset.onclick();
 elements.example.onclick();assert.deepEqual(values(),['','HELLO','','WORLD'],elements.note.textContent);
 // Compare every command/output dot to the unmodified Qt screenshot.
 const expected=JSON.parse(require('node:child_process').execFileSync('python3',['compare.py'],{encoding:'utf8'}));
 for(const [i,marks] of expected.entries())assert.deepEqual(elements.log.children[i].marks,new Set(marks));
 console.log('PASS 7,140 canvas dot positions against Qt');
 elements.clip.onclick();
 assert.equal(elements.log.children[5].marks.size,4);
 assert.equal(elements.log.children[2].marks.size,4);
 elements.pin.onclick();
 assert.equal(run('pins.size'),2,elements.note.textContent);
 assert.equal(run('source()[5].slice(1)'),';');
 for(const [i,marks] of expected.entries())assert.deepEqual(elements.log.children[i].marks,new Set(marks));
 elements.replay.onclick();assert.match(elements.note.textContent,/All outputs match/);
 buttons[1].onclick();assert.equal(values().at(-1),'WORLD');
 await elements.reset.onclick();
 elements.entry.value='echo hello';submit();buttons[0].onclick();assert.deepEqual(values(),['HELLO','']);
 await elements.reset.onclick();
 for(const bad of ['a'.repeat(31),'$ls;typo;','$ls;'.repeat(101),'echo ✿']){
  elements.entry.value=bad;submit();assert.equal(values().length,0);
 }
 const cases=JSON.parse(fs.readFileSync('evidence/cases.json'));
 const groups=JSON.parse(fs.readFileSync('evidence/glyphs.json'));
 for(const [b,batch] of cases.entries()){
 await elements.reset.onclick();
 for(const [i,[cmd,want]] of batch.entries()){
  elements.entry.value='$'+cmd+';';submit();
  assert.equal(values().length,i+1,cmd+' '+elements.note.textContent);
  assert.equal(values().at(-1),want,cmd);
  assert.equal(run('historyRows.at(-1).heading'),('$ '+cmd.toUpperCase()).trimEnd());
  assert.deepEqual(Array.from(run('historyRows.at(-1).ids')),groups[b][i]);
  if(i===30){elements.replay.onclick();assert.match(elements.note.textContent,/All outputs match/)}
 }
 elements.pin.onclick();
 assert.equal(run('pins.size'),run('nextRow-historyRows.length'),elements.note.textContent);
 }
 await elements.reset.onclick();
 run("append('$echo one > f;$echo two >> f;$cat f;$true;')");
 elements.clip.onclick();
 assert(elements.log.children[3].marks.size>4 && elements.log.children[4].marks.size>4);
 elements.pin.onclick();assert.equal(run('pins.size'),2);
 await elements.reset.onclick();run("append('$true;'.repeat(99))");
 run('append("echo hi")');assert.equal(run('nextRow'),99);
 run('append("ls")');assert(elements.run.disabled);
 console.log('PASS embedded Fine Print, examples, reverse replay, reset, validation and 100 Qt glyph sequences + guest results');
})().catch(e=>{console.error(e.message);process.exitCode=1})
