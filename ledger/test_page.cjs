// Exercise the literal inline script, using minimal DOM and canvas stand-ins.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
process.chdir(__dirname);
const page=fs.readFileSync('demo.html','utf8');
class Element{
 constructor(){this.children=[];this.classList={toggle(){}};this.value='';this.dataset={}}
 append(...a){this.children.push(...a)}
 replaceChildren(...a){this.children=a}
 get firstElementChild(){return this.children[0]}
 setAttribute(){}
 focus(){}
 getContext(){return {fillRect(){}}}
}
const elements=Object.fromEntries([...page.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
elements.entry.value=page.match(/id="entry"[^>]+value="([^"]+)"/)[1];
elements.log.append(new Element());
const buttons=[...page.matchAll(/data-op="([^"]+)"/g)].map(m=>Object.assign(new Element(),{dataset:{op:m[1]}}));
const document={getElementById:k=>elements[k],createElement:()=>new Element(),querySelectorAll:q=>q==='button'?[...buttons,elements.run,elements.replay,elements.copy,elements.reset,elements.example]:buttons};
const context=vm.createContext({document,URL,Blob,atob,WebAssembly,console});
const run=s=>vm.runInContext(s,context);
const submit=()=>elements.cmd.onsubmit({preventDefault(){}});
const values=()=>Array.from(run('historyRows.map(r=>r.text)'));
(async()=>{
 await run(page.split('<script>')[1].split('</script>')[0]);
 assert(run('ready'),elements.note.textContent);
 assert.deepEqual(Buffer.from(run('font')),fs.readFileSync('Ledger110.ttf'));
 submit();assert.deepEqual(values(),['HELLO','','HELLO','','WORLD','A'],elements.note.textContent);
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
 for(const [i,[cmd,want]] of cases.entries()){
  elements.entry.value='$'+cmd+';';submit();
  assert.equal(values().length,i+1,cmd+' '+elements.note.textContent);
  assert.equal(values().at(-1),want,cmd);
  assert.deepEqual(Array.from(run('historyRows.at(-1).ids')),groups[i]);
  if(i===97){elements.replay.onclick();assert.match(elements.note.textContent,/All outputs match/)}
 }
 assert(elements.run.disabled);
 console.log('PASS embedded Ledger, examples, reverse replay, reset, validation and 100 Qt glyph sequences + guest results');
})().catch(e=>{console.error(e.message);process.exitCode=1})
