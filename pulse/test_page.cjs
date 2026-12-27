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
 assert.deepEqual(Buffer.from(run('font')),fs.readFileSync('Pulse19.ttf'));
 submit();assert.deepEqual(values(),['00','01','01','08','08']);
 elements.replay.onclick();assert.match(elements.note.textContent,/All outlines match/);
 buttons[0].onclick();assert.equal(values().at(-1),'08');
 elements.entry.value='$inc;typo';submit();assert.equal(values().length,6);
 buttons[1].onclick();assert.equal(values().at(-1),'09');
 buttons[2].onclick();assert.equal(values().at(-1),'10');
 await elements.reset.onclick();
 elements.entry.value='$inc;'.repeat(101);submit();assert.equal(values().length,0);
 elements.entry.value='$inc;'.repeat(100);submit();
 const qt=fs.readFileSync('evidence/repeat.csv','utf8').trim().split('\n').slice(1).map(s=>s.split(',')[3]);
 assert.deepEqual(values(),qt);
 elements.replay.onclick();assert.match(elements.note.textContent,/All outlines match/);
 assert(elements.run.disabled);
 await elements.reset.onclick();buttons[0].onclick();assert.deepEqual(values(),['00']);
 console.log('PASS embedded font, example, replay, controls, validation, 100 Qt results and session reset');
})().catch(e=>{console.error(e.message);process.exitCode=1})
