const {chromium}=require('playwright'),assert=require('assert'),http=require('http'),fs=require('fs'),path=require('path');
const out=process.argv[2];if(!out)throw Error('Usage: node web/test_native_css.cjs OUTPUT_DIR');fs.mkdirSync(out,{recursive:true});
(async()=>{
 const file=path.resolve(__dirname,'../demo.html');
 const server=http.createServer((req,res)=>{res.setHeader('Content-Type','text/html');res.end(fs.readFileSync(file));});await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const browser=await chromium.launch({headless:true,...(process.env.RISC_CHROMIUM?{executablePath:process.env.RISC_CHROMIUM}:{})});
 const page=await browser.newPage({viewport:{width:1120,height:1000}});await page.goto('http://127.0.0.1:'+server.address().port+'/');await page.waitForFunction(()=>document.querySelector('#engineBadge').classList.contains('ready'));
 await page.locator('#nativeDetails summary').click();
 const cases=['echo HELLO','echo NATIVE','run calc 4+5','false || echo YES','set x 7;echo $x','echo "A;B | C"','echo FIRST;echo SECOND','load;exec NATIVE'];
 for(let i=0;i<cases.length;i++){
  if(i===7)await page.locator('#payloadSelect').selectOption('payloads/hello.rfx');
  await page.locator('#nativeInput').fill(cases[i]);await page.locator('#nativeRun').click();
  await page.waitForFunction(()=>document.querySelector('#nativeStatus').textContent.startsWith('Font loaded'));
  await page.locator('#nativeglyph').screenshot({path:path.join(out,'native-v10-'+i+'.png')});
  console.log(i,cases[i]);
 }
 await browser.close();server.close();
})().catch(e=>{console.error(e);process.exit(1)});
