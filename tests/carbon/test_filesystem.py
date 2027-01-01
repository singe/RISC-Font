"""Exercise release outlines first. Decode physical blocks with a separate diagnostic font."""
from repo_paths import ROOT
from carbon.run_results import output_dir
from native import *
from capacity import cabinet,wrap
from kernel.disk import COUNT,DIRECTORY,WIDTH,STACK,USED
from font.ttasm import Emitter,read,ex,Expr
from fontTools.ttLib import TTFont
import tempfile,hashlib
font=test_font
probe_read,probe_write=(263,262) if current_editor else (199,198)
results=[]
def check(label,jobs,probes=False,document=None):
    groups,screen=parts([c for c,_ in jobs])
    def exercise(path,probe=None):
        history=[]
        from paper import restore
        with (Session(path) if document is None else restore(document,path)) as s:
            for (cmd,lines),ids in zip(jobs,groups,strict=True):
                assert run(s,ids),cmd
                if ' | ' in cmd and probe is None:
                    print(cmd,outline(s,ids[-1:]).points[1].y,'slices',flush=True)
                history[:0]=wrap('$ '+cmd)+lines
            for again in range(2):
                if again:
                    for ids in reversed(groups):assert run(s,ids)
                got=display(s,screen)
                for i,(a,b) in enumerate(zip(got,(history+['']*H)[:H],strict=True)):
                    assert a==b,(label,i,a,b,got[max(0,i-2):i+4],history[max(0,i-2):i+4])
                if probe:probe(s)
    exercise(font)
    results.append(dict(test=label,commands=len(jobs),replay=True))
    print('PASS',label,len(jobs),flush=True)
    if not probes:return
    # Each diagnostic glyph returns up to 2048 raw coordinates. The
    # independent reader below does not call the filesystem or emulator.
    with tempfile.TemporaryDirectory() as tmp,TTFont(font) as f:
        gids=[i for i,n in enumerate(f.getGlyphOrder()) if f['glyf'][n].isComposite() and getattr(f['glyf'][n],'program',None) and f['glyf'][n].components[0].glyphName==f['glyf'][f.getGlyphName(groups[-1][-1])].components[0].glyphName][-20:]
        assert not set(gids).intersection(sum(groups,[]))
        extra=Emitter();extra.code.extend(f['fpgm'].program.getBytecode())
        extra.fdef(probe_read,lambda:(extra.put(Expr(read(0).code+[0x46])),extra.ws(0,read(0)+1)))
        extra.fdef(probe_write,lambda:(extra.put(read(0),'SWAP','SCFS'),extra.ws(0,read(0)-1)))
        f['fpgm'].program=extra.program()
        runs=[]
        for pos,n in [(DIRECTORY,USED+1-DIRECTORY),(14000,12288),(50600,10240)]:
            for j in range(0,n,2048):
                gid=gids.pop();length=min(2048,n-j)
                e=Emitter();e.code.append(0);e.put(0,'SZP2');e.ws(0,pos+j);e.loop(length,probe_read)
                e.put(1,'SZP2');e.ws(0,length-1);e.loop(length,probe_write)
                f['glyf'][f.getGlyphName(gid)].program=e.program()
                runs.append((gid,length))
        tmpfont=Path(tmp)/'read.ttf';f.recalcBBoxes=False;f.save(tmpfont)
        def probe(s):
            words=[]
            for gid,length in runs:
                pts=outline(s,[gid]).points
                words.extend(pts[j].y for j in range(length))
            allocated=words[USED-DIRECTORY]
            disk=b''.join(v.to_bytes(3,'little') for v in words[USED-DIRECTORY+1:])
            assert len(disk)==67584
            seen=set();files={}
            for i in range(32):
                record=words[i*WIDTH:(i+1)*WIDTH]
                name=bytes(record[:8]).split(b'\0')[0].decode()
                n=int.from_bytes(bytes(record[8:12]),'little')
                chain=record[13:13+record[12]]
                assert len(chain)==(n+191)//192
                assert not seen.intersection(chain)
                seen.update(chain)
                if not name:assert not chain and not n;continue
                files[name]=b''.join(disk[(k-1)*192:k*192] for k in chain)[:n]
            assert len(seen)==allocated and seen<=set(range(1,COUNT+1))
            if len(probes)==32:assert allocated==COUNT
            assert files.keys()==probes.keys()
            for key,want in probes.items():assert files[key]==want,(key,len(files[key]),len(want))
            results[-1].update(bytes=len(disk),sha256=hashlib.sha256(disk).hexdigest(),files=len(files))
        exercise(tmpfont,probe)
        print('PASS independent physical readback of all 67584 bytes and replay',flush=True)
if __name__=='__main__':
    def tests(label,items):
        check(label,[(a,b.splitlines()) for a,b in items])
    tests('metadata and file operations',[
        ('df','TOTAL USED FREE\n67584 0 67584'),('touch a',''),('du a','0'),('echo Alpha > a',''),
        ('stat a','a 6 1'),('cp a A',''),('cmp a A','SAME'),('mv A b',''),('ls -l','-rw- a 6 1\n-rw- b 6 1' if current_editor else 'a 6 1\nb 6 1'),
        ('mv a b','EXISTS'),('status','1'),('cat b | lower > c',''),('cmp b c','DIFFER'),('status','1'),
        ('truncate c 3',''),('cat c','alp'),('append b c',''),('cat c','alpAlpha'),('cp c c','ERR'),
        ('rm b',''),('stat b','ERR'),('touch toolong8','ERR'),('touch abcdefg',''),('fsck','OK')])
    tests('8192 bytes and fragmented reuse',[
        ('echo Abcd > a',''),('truncate b 192',''),('truncate c 193',''),('rm b',''),('truncate a 8187',''),
        ('echo tail > z',''),('append z a',''),('stat a','a 8192 43'),('truncate a 8193','ERR'),
        ('dd a t 8187 5',''),('cat t','tail'),('dd a p 0 5',''),('cat p','Abcd'),('cp a big',''),
        ('cmp a big','SAME'),('dd big bad 8190 3','ERR'),('truncate big 8191',''),('cmp a big','DIFFER'),
        ('rm big',''),('rm a',''),('rm z',''),('rm t',''),('rm p',''),('rm c',''),('df','TOTAL USED FREE\n67584 0 67584'),('fsck','OK')])
    tests('full disk and rollback',[('truncate a 8064','')]+[('cp a '+c,'') for c in 'bcdefgh']+
        [('truncate i 2880',''),('write j abc',''),('df','TOTAL USED FREE\n67584 67584 0'),
         ('echo bad > k','DISK FULL'),('status','1'),('stat k','ERR'),('echo '+'Z'*100+' >> j',''),
         ('echo '+'Q'*100+' >> j','DISK FULL'),('stat j','j 104 1'),('cat j','abc'+'Z'*29+'\n'+'Z'*32+'\n'+'Z'*32+'\n'+'Z'*7),
         ('rm a',''),('cp b k',''),('cmp k b','SAME'),('fsck','OK')])
    jobs,names,content=cabinet()
    check('full nonzero volume',jobs,dict.fromkeys(names,content))
    (output_dir('carbon','native')/'filesystem.json').write_text(json.dumps(results,indent=2)+'\n')
