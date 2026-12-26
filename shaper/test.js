const fs=require('node:fs'), assert=require('node:assert/strict');
const file=fs.readFileSync(__dirname+'/RISC-Font-v1.5.ttf');
const shape=require('./host')(file);
const rom=fs.readFileSync('rom.bin');
assert(file.includes(rom));
let total=0;
function check(cmd,expected){
  const out=shape('$'+cmd+';');
  assert.equal(out.ok,1,cmd);
  assert.equal(out.guest,cmd);
  assert.equal(out.boots,1);
  const result=require('node:child_process').spawnSync(process.argv[2],[cmd],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
  assert.equal(out.stdout,result.stdout);
  assert.equal(out.steps,Number(result.stderr.match(/guest_steps=(\d+)/)[1]));
  assert.equal(out.display,out.stdout.replace(/\n$/,'')||' ');
  if(expected!==undefined)assert.equal(out.stdout,expected);
  if(total++<8) console.log(cmd,JSON.stringify(out.stdout),out.steps);
}
check('echo something completely new | grep completely','something completely new\n');
check('echo something completely new | grep Completely','');
check('echo abc def | grep bc','abc def\n');
check('echo acb def | grep bc','');
check('echo AbC  dEf | grep C','AbC  dEf\n');
check('echo AbC  dEf | wc','1 2 9\n');
check('echo ' + 'x'.repeat(114) + ' | grep x','x'.repeat(114)+'\n');
check('echo hello! 29@#$% | grep 29','hello! 29@#$%\n');
for(let i=0;i<100;i++){
  const word=require('node:crypto').randomBytes(5+i%40).toString('hex');
  check('echo '+word+' | grep '+word.slice(2,8),word+'\n');
  check('echo '+word+' | grep Z'+word.slice(2,8),'');
}
for(const line of ['hello','$echo hello | grep x','echo a | grep a;','$echo α | grep a;',
                   '$echo '+'x'.repeat(115)+' | grep x;','$ls;']){
  const out=shape(line);assert.equal(out.ok,0);assert.equal(out.steps,0);
}
// Replace only the first RV instruction with EBREAK. A functional shaper
// should still copy the line but produce zero bytes in exactly one step.
const altered=Buffer.from(file);
altered.writeUInt32LE(0x00100073,file.indexOf(rom));
const halted=require('./host')(altered)('$echo abc def | grep bc;');
assert.equal(halted.steps,1);assert.equal(halted.stdout,'');assert.equal(halted.guest,'echo abc def | grep bc');
console.log(total,'reference comparisons passed plus 6 fallback checks and ROM halt control');
