import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from font.layout import N,W,LIMIT
from catalog import catalog
import base64,hashlib,os,json,html
from city import skyline
os.chdir(Path(__file__).resolve().parent)
font=Path('../copy/RISCFont-v1.51.ttf').read_bytes()
assert hashlib.sha256(font).hexdigest()=='7be4954dfc2349ec17e33ba1651e5af71644b7497ecf188f70622d35e72c7fbf'
module=Path('../layout/layout.wasm').read_bytes()
assert hashlib.sha256(module).hexdigest()=='2006844946dd612f8d8a58512807a52cd7d97ccfe7deaa0d0a27f6c7d3a39bc5'
def enc(b):return base64.b64encode(b).decode()
def build(path,font,blank,example,cursor,width,px):
    def sheet(s):return blank[:cursor]+s+blank[cursor:]
    demo=bool(blank)
    records=[
      ['Welcome','Start with the basics','echo Hello from a font;run fib 8;echo NEON > msg;cat msg | lower;fsck;','cat msg','Read the original uppercase message. The pipe changed only its output.'],
      ['Files & scripts','Write, append and execute','echo north > log;echo south >> log;write go cat log;source go;ls -l;','source go','Run the saved script to read both lines. Try saving and reopening this sheet.'],
      ['RISC-V programs','Run code and load a program','run calc 7+3;run fib 8;load args;args neon city;','args one two three','The loaded program prints the length of each argument.'],
      ['Text pipelines','Select fields and change case','echo 1:CYAN > rgb;echo 2:PINK >> rgb;echo 3:VIOLET >> rgb;cat rgb;table -n -l 2 rgb;','cut -d: -f2 rgb | paste -sd,','Join the second column with commas. Use cat rgb to inspect the original.'],
      ['Executable files','Decode, chmod and run',Path('../examples/executables/Paste.txt').read_text()+'rm pkg.b64;ls -l;./vowels Johannesburg;','./vowels RISC Font','This C program lives on disk. Try chmod -x vowels and run it again. Restore the bit with chmod +x vowels.'],
      ['Directories & PATH','Find an executable by name',Path('../examples/executables/Paste.txt').read_text()+'rm pkg.b64;mkdir bin;mv vowels bin;export PATH=/bin;vowels hello;','vowels AEIOU','The shell searches /bin. Try ls -l /bin or echo $PATH. Save and reopen this sheet to run vowels again.'],
      ['C filesystem ABI','Build paths inside a C program',Path('../examples/file-api/relay.txt').read_text()+'rm pkg.b64;mkdir data;mkdir tmp;echo Hello from C > /data/note;./relay note;','cat /tmp/note','Relay built both paths in guest memory. Try echo neon > /data/test; then ./relay test; and cat /tmp/test;'],
      ['Compile C','Build two programs inside the font',Path('../examples/compiler/fixtures/Compiler.txt').read_text()[1:].split(chr(0xe001))[0],'./a.out | ./up | lower','The compiler created both executables from C text. Try cat up.c; to see the filter. It expects lowercase ASCII letters and newlines.'],
      ['Two C stages','Pipe one uploaded program into another',Path('../examples/multi-stage/fixtures/Pipeline.txt').read_text()[1:].split(chr(0xe001))[0],'stat /tmp/result','Both ./lower and ./grep are uploaded C programs. Expect 3,584 bytes. Try dd /tmp/result p 0 448; then cat p;'],
      ['C pipeline stage','Run an uploaded RV32I filter',Path('../examples/pipeline-stage/fixtures/Pipeline.txt').read_text()[1:].split(chr(0xe001))[0],'stat /tmp/result','The compiled ./lower read 8,192 bytes. grep kept 3,584. Type dd /tmp/result p 0 448; then cat p; to see the first block.'],
      ['8 KiB C copy','Copy a full file through descriptors',Path('../examples/stream-copy/fixtures/Relay.txt').read_text()[1:].split(chr(0xe001))[0],'./relay big','Relay copies /data/big to /tmp/big in 32-byte chunks. Try cmp /data/big /tmp/big; to verify all 8,192 bytes.'],
      ['Cross-directory pipeline','Read /data and write /tmp',Path('../examples/directory-pipeline/Pipeline.txt').read_text()[1:].split(chr(0xe001))[0],'stat /tmp/result','Check the 3,584-byte output. Try ls -l /data or run cat /data/big | lower | grep hello > /tmp/result again. End with a semicolon.'],
      ["Scriptorium","Run a saved report",Path("../examples/scriptorium/Scriptorium.txt").read_text()[1:].split(chr(0xe001))[0],"source -s report /data/big out","At each PAUSED type resume; (three times in total). Then type status;cat out; Expect 0 and matches 64. Try source -s report none out;status;cat out;"],
      ["Hair Trigger","Type on a busy sheet",Path("../examples/hair-trigger/Typing.txt").read_text()[1:].split(chr(0xe001))[0],"cat f | lower","Type cat f | lower; then save, reopen and try uname -a;"],
      ["Kindling","Compile an 8 KiB lowercase filter",Path("../examples/kindling/Kindling.txt").read_text()[1:].split(chr(0xe001))[0],"cc l.c -o lower","Run cc l.c -o lower; then cat /data/big | ./lower | grep hello > /tmp/result; and stat /tmp/result; Expect result 3584 19. Inspect the source with cat l.c;"],
      ["Fine Editor","Edit and compile a C file",Path("../examples/fine/Fine.txt").read_text()[1:].split(chr(0xe001))[0],"p",'At > print with p; then type c 2; followed by :puts("Hello@@Neon")@; and w;q; At $ type cc hi.c;./a.out;'],
      ["Awaiting Input","Reply to a waiting C program",Path("../examples/input/Awaiting.txt").read_text()[1:].split(chr(0xe001))[0],"one | two","Already running. At > reply with one | two; then save and reopen. At > type hello; and at $ type status;"],
      ['Groundhog Day','Carry three records into a new sheet','appendln a AA;appendln a AB;appendln a AC;','roll','Keep this sheet. Transcribe the displayed rows into a new process and check cat a and fsck.'],
      ['Carbon Bridge','Restore a disk without its history',Path('../examples/bridge/fixtures/Bridge.txt').read_text()[1:].split(chr(0xe001))[0],'/bin/a.out','The font rebuilt this disk from a checkpoint. Run /bin/a.out for hello, then cat /bin/a and cat a. Type snap to export it again.'],
      ['8 KiB pipeline','Stream, filter and redirect',None,'stat result','The pipeline filtered 8,192 bytes into 3,584. Run fsck next. Replaying the full sheet can take 25 seconds or more.']
    ]
    demos=[dict(name=n,desc=d,text=sheet(s) if s else example,tryit=t,tip=h) for n,d,s,t,h in records] if demo else []
    config=dict(initial=dict(tryit='fsck',tip='Insert a filesystem check, then type a semicolon to run it.') if demo else None,catalog=catalog if demo else {},font=enc(font),module=enc(module),blank=blank,example=example,demos=demos,
                prefix=blank[:cursor],suffix=blank[cursor:],trailing=len(blank)-cursor,width=width,px=px,
                separator=';' if demo else '',units=N if demo else 0,chunk=W,limit=LIMIT if demo else 16384)
    out=Path('page.html').read_text()
    for key,value in dict(PASTE=html.escape(Path('../examples/executables/Paste.txt').read_text()),ASSETS=json.dumps(config).replace('<',r'\u003c'),CITY=skyline(),CSS=Path('ui.css').read_text(),
       JS=Path('../layout/runtime.js').read_text()+Path('editor.js').read_text(),
       LICENSE=html.escape('\n'.join(Path('../layout/'+k+'-LICENSE').read_text() for k in ['HarfBuzz','FreeType']))).items():
        out=out.replace('@@'+key+'@@',value)
    Path(path).write_text(out)
if __name__=='__main__':
    build('Carbon-Copy-Neon.html',font,Path('../copy/Prompts.txt').read_text(),Path('../copy/Pipeline.txt').read_text(),1,840,40)
