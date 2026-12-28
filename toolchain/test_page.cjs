// Exercise the literal inline script, using minimal DOM and canvas stand-ins.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
process.chdir(__dirname);
const page=fs.readFileSync('demo.html','utf8');
class Element{
 constructor(){this.style={};this.children=[];this.clientHeight=360;this.offsetHeight=40;this.scrollTop=0;this.classList={toggle(){}};this.value='';this.dataset={}}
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
const context=vm.createContext({document,URL,Blob,atob,WebAssembly,console,setTimeout});
const run=s=>vm.runInContext(s,context);
const submit=()=>elements.cmd.onsubmit({preventDefault(){}});
const lines=(n)=>Array.from(run('screen.slice(0,'+n+').map(r=>r.text)'));
(async()=>{
 await run(page.split('<script>')[1].split('</script>')[0]);
 assert.equal(run('budgetData.reclaimed'),34031);
 const orders=new Set();
 for(let k=32;k<127;k++){
  if(k===59)continue;
  elements.letter.value=String.fromCharCode(k);elements.letter.oninput();
  const ids=elements.tokens.innerHTML.match(/[0-9]+/g);
  assert.equal(new Set(ids).size,5);
  orders.add(ids.join(','));
 }
 assert.equal(orders.size,94);
 assert.equal(run('historyRows.length'),0);
 console.log('PASS 94 distinct five-writer orders and glyph budget');
 assert.match(elements.budget.textContent,/3,744 additional bytes/);
 elements.reuse.value='100';elements.reuse.oninput();
 assert.match(elements.budget.textContent,/9,520 additional bytes/);
 console.log('PASS capacity model endpoints');
 assert(run('ready'),elements.note.textContent);
 assert.deepEqual(Buffer.from(run('font')),fs.readFileSync('Toolchain1291.ttf'));
 for(const mode of ['typing','commit','all']){
  elements.kind.value=mode;elements.kind.onchange();
  assert.equal((elements.bars.innerHTML.match(/class="pair"/g)||[]).length,10);
  assert.match(elements.headline.textContent,/median latency/i);
 }
 assert.equal(run('bulk+sheet.slice(1)'),fs.readFileSync('Import.txt','utf8'));
 assert.equal(run('sheet'),fs.readFileSync('Prompts.txt','utf8'));
 elements.entry.value='echo silent';elements.entry.oninput();
 assert.equal(run('historyRows.length'),0);
 elements.entry.value+=';';elements.entry.oninput();
 assert.deepEqual(lines(2),['$ echo silent','silent'],elements.note.textContent);
 elements.toggle.onclick();assert(elements.log.hidden);
 assert(elements.source.textContent.startsWith('U+E000  echo silent;'));
 await elements.reset.onclick();
 elements.example.onclick();
 assert.deepEqual(lines(6),['$ cat a','world','$ write a world','$ cat a','hello','$ write a hello'],elements.note.textContent);
 elements.clip.onclick();assert(elements.log.scrollTop>0);
 run("append('echo one > f;echo two >> f;cat f;run fib 8;')");
 assert.equal(elements.log.scrollTop,0);
 const expected=JSON.parse(require('node:child_process').execFileSync('python3',['compare.py'],{encoding:'utf8'}));
 for(const [i,marks] of expected.entries())assert.deepEqual(elements.log.children[i].marks,new Set(marks),'Qt row '+i);
 console.log('PASS 15,680 canvas positions against Qt');
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 buttons.find(b=>b.dataset.op==='cat a').onclick();assert.equal(lines(2)[1],'world');
 await elements.reset.onclick();
 for(const bad of ['a'.repeat(129),'ls;;ls;','ls;'.repeat(102),'echo ✿']){
  elements.entry.value=bad;submit();assert.equal(run('historyRows.length'),0);
 }
 run("append('echo goo goo ;echo foo bar > baz;ls;cat baz;echo baz quux >> baz;cat BAZ;ls;cat BAZ;cat BAZ;rm BAZ;')");
 assert.deepEqual(lines(8),['$ rm BAZ','ERR','$ cat BAZ','ERR','$ cat BAZ','ERR','$ ls','baz']);
 run("append('cat baz;echo Upper > BAZ;ls;')");
 assert.deepEqual(lines(6),['$ ls','baz BAZ','$ echo Upper > BAZ','$ cat baz','foo bar','baz quux']);
 run("append('rm BAZ;ls;cat baz;')");
 assert.deepEqual(lines(5),['$ cat baz','foo bar','baz quux','$ ls','baz']);
 await elements.reset.onclick();
 const cases=JSON.parse(fs.readFileSync('evidence/cases.json'));
 const [groups,screen]=JSON.parse(fs.readFileSync('evidence/glyphs.json'));
 let transcript=[];
 for(const [i,[cmd,want]] of cases.entries()){
  elements.entry.value=cmd+';';elements.entry.oninput();
  assert.equal(run('historyRows.length'),i+1,cmd+' '+elements.note.textContent);
  assert.deepEqual(Array.from(run('historyRows.at(-1).ids')),groups[i]);
  transcript=['$ '+cmd,...(want?want.split('\n'):[]),...transcript];
  assert.deepEqual(lines(transcript.length),transcript);
 }
 assert.deepEqual(Array.from(run('rowIds')),screen);
 assert.equal(run('shape(source()).length'),groups.slice(-5).flat().length+4+screen.length);
 assert.equal(run('shape(bulk+source().slice(1)).length'),groups.flat().length+3+screen.length);
 assert(elements.run.disabled);
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 await elements.reset.onclick();
 elements.fill.onclick();
 assert.match(elements.note.textContent,/176 distinct rows match/);
 assert.equal(new Set(lines(176)).size,176);
 assert.equal(lines(176).at(-1),'line012');
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 await elements.reset.onclick();
 elements.wide.onclick();
 assert.equal(run('used()'),5,elements.note.textContent);
 assert.equal(run('historyRows[0].cmd.length'),128);
 assert.equal(lines(6)[5],'01234567890123456789012345678901');
 await elements.reset.onclick();
 await elements.capacity.onclick();
 assert.match(elements.note.textContent,/All 48 rows match/);
 assert.equal(lines(49).at(-1),'47'+'V'.repeat(17));
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 await elements.reset.onclick();
 await elements.rr.onclick();
 assert.deepEqual(lines(17),['$ cat f | cut -d: -f2 | lower',...Array(4).fill(['amber','coral','olive','azure']).flat()],elements.note.textContent);
 assert.equal(elements.sliceMeter.textContent,10);
 elements.fieldCount.onclick();await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ cat f | cut -d: -f2 | wc','16 16 96']);
 elements.fieldSave.onclick();await elements.rr.onclick();
 elements.countG.onclick();assert.deepEqual(lines(2),['$ wc g','16 16 96']);
 elements.fieldCount.onclick();elements.pattern1.value='-d : -f 3';elements.pattern1.oninput();await elements.rr.onclick();
 assert.equal(lines(2)[1],'16 16 880');
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 console.log('PASS C cut, field selection, redirection and replay');
 await elements.reset.onclick();
 elements.hello.onclick();await elements.rr.onclick();
 assert.equal(lines(1)[0],'$ cat f | lower | grep hello > g',elements.note.textContent);
 assert.equal(elements.sliceMeter.textContent,18);
 elements.countG.onclick();
 assert.deepEqual(lines(2),['$ wc g','3 3 276']);
 elements.readG.onclick();
 assert.equal(lines(10)[9],'47'+'v'.repeat(12)+'hello');
 elements.sink.value=' >> g';elements.sink.onchange();
 await elements.rr.onclick();
 elements.countG.onclick();
 assert.deepEqual(lines(2),['$ wc g','6 6 552']);
 elements.reverseJob.onclick();
 await elements.rr.onclick();
 elements.countG.onclick();
 assert.deepEqual(lines(2),['$ wc g','3 3 276']);
 run("choose(['tail','tr','wc'])");
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ tail -n 2 f | tr A Z | wc','2 2 180']);
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 console.log('PASS redirected file, append, readback, new utility presets and replay');
 elements.countHello.onclick();
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ lower f | grep hello | wc','3 3 276']);
 run("choose(['pump','grep','tally'])");
 elements.pattern1.value='V';elements.pattern1.oninput();
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ pump f | grep V | tally','180 14930']);
 run("choose(['cat','upper','wc'])");
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ cat f | upper | wc','16 16 1524']);
 console.log('PASS mixed pipelines and custom grep argument');
 run("choose(['pump','lower','tally'])");
 await elements.rr.onclick();
 assert.match(elements.pipelineResult.textContent,/lower waited 12 times for input and 23 times for output/);
 assert.deepEqual(lines(2),['$ pump f | lower | tally','1524 158433']);
 assert.equal(elements.writeWait.textContent,11);
 assert.equal(elements.readWait.textContent,12);
 assert.equal(elements.writeB.textContent,23);
 assert.equal(elements.readB.textContent,24);
 assert.equal(elements.sliceMeter.textContent,16);
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 console.log('PASS three compiled tasks, both wait directions and replay');
 elements.twice.onclick();
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ pump f | tally | tally','12 554']);
 elements.invert.onclick();
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ lower f | upper | tally','1524 113121']);
 run("choose(['tally','',''])");
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ tally f','1524 113249']);
 run("choose(['lower','','tally'])");
 await elements.rr.onclick();
 assert.deepEqual(lines(2),['$ lower f | tally','1524 158433']);
 console.log('PASS custom jobs, repeated tally, swapped filters and optional stages');
 await elements.tally.onclick();
 assert.match(elements.note.textContent,/Verified 1,524 bytes/);
 assert.equal(lines(2)[1],'1524 113249');
 assert.equal(elements.readWait.textContent,24);
 assert.equal(elements.writeWait.textContent,23);
 await elements.lower.onclick();
 assert.match(elements.note.textContent,/Verified 48 lowercase/);
 assert.equal(lines(49)[48],'47'+'v'.repeat(12)+'hello');
 elements.step.value=elements.step.max;elements.step.oninput();
 assert.match(elements.stepName.textContent,/lower/);
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 console.log('PASS compiled tasks, 47 handoffs, trace and replay');
 await elements.reset.onclick();
 await elements.pressure.onclick();
 assert.match(elements.note.textContent,/Verified all 6 output rows/);
 assert.match(elements.pipelineResult.textContent,/1 × 128 . 52 = 180 bytes/);
 assert.equal(lines(7)[0],'$ cat f | grep V | cat');
 assert.equal(lines(7)[6],'47'+'V'.repeat(12)+'hELLo');
 assert.equal(run('historyRows.at(-1).drains'),1);
 await elements.allBytes.onclick();
 assert.match(elements.note.textContent,/Verified all 48 output rows/);
 assert.equal(run('historyRows.length'),18);
 assert.equal(run('historyRows.at(-1).drains'),11);
 assert.equal(lines(49)[48],'47'+'V'.repeat(12)+'hELLo');
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 console.log('PASS 180 and 1524 bytes, drain counts and replay');
 await elements.reset.onclick();
 await elements.pipeline.onclick();
 assert.match(elements.note.textContent,/Pipeline passed/);
 assert.match(elements.pipelineResult.textContent,/180 bytes matched · \d+ of 27 slices/);
 assert.deepEqual(lines(2),['$ cat f | grep V | wc','2 2 180']);
 run("append('cat f | grep -v V | wc;cat f | grep -o V | wc;')");
 assert.deepEqual(lines(4),['$ cat f | grep -o V | wc','47 47 94','$ cat f | grep -v V | wc','14 14 1344']);
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 console.log('PASS full-file pipeline, inverse, occurrences and replay');
 await elements.reset.onclick();
 await elements.process.onclick();
 assert.match(elements.note.textContent,/Full file passed/);
 assert.deepEqual(Array.from(run('historyRows.slice(-5).map(r=>r.slices)')),JSON.parse(fs.readFileSync('evidence/slices.json')).slices.slice(-5).map(x=>x[1]));
 assert.equal(lines(49).at(-1),'47'+'Z'.repeat(17));
 elements.replay.onclick();assert.match(elements.note.textContent,/All rows match/);
 await elements.reset.onclick();
 elements.frequency.onclick();
 assert.deepEqual(lines(3),['$ sort fruit|uniq -c|sort -nr','      3 pear','      1 apple'],elements.note.textContent);
 await elements.reset.onclick();
 await elements.unix.onclick();
 assert.match(elements.note.textContent,/44 Linux comparisons passed/);
 await elements.reset.onclick();
 await elements.suite.onclick();
 assert.match(elements.note.textContent,/100 commands passed. All 173 rows match/);
 console.log('PASS 100 sequential submissions, 173 rows, replay and exact Qt glyph IDs');
})().catch(e=>{console.error(e.stack.slice(0,900));process.exitCode=1})
