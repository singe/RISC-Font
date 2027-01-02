"""Emit the standalone command guide into fpgm. No editor-side dispatch."""
from textwrap import wrap
from font.ttasm import read, ex
from kernel import disk

VERSION = '1.51'
SYSTEM = 'RISC Font'
RELEASE = 'Scriptorium'
# Each synopsis must fit the 32-column guest display after wrapping.
GROUPS = {
'Shell': {
 'export':'export PATH=/bin:/tools',
 'install':'install NAME','data':'data HEX','commit':'commit CHECK','abort':'abort',
 'commands':'commands', 'help':'help [NAME]', 'programs':'programs',
 'uname':'uname [-a|-s|-r|-m]', 'echo':'echo [TEXT]', 'sum':'sum DIGIT',
 'set':'set NAME VALUE','get':'get NAME','status':'status','true':'true','false':'false',
 'source':'source [-s] FILE [A B]','batch':'batch [-s] FILE|- [A B]','resume':'resume','cancel':'cancel','eof':'eof (at INPUT)',
 'run':'run NAME [ARGS]','load':'load NAME','unload':'unload NAME','exec':'exec [ARGS] (unnamed image only)'},
'Files': {
 'roll':'roll','snap':'snap','restore':'restore',
 'ed':'ed FILE', 'cc':'cc FILE.c [-o OUT]', 'csrc':'csrc FILE C-TEXT (@ means ;)',
 'mkdir':'mkdir DIR','rmdir':'rmdir DIR','pwd':'pwd','cd':'cd [DIR]',
 'chmod':'chmod +x|-x FILE','./':'./FILE [ARGS]',
 'ls':'ls [-l] [DIR]','df':'df','fsck':'fsck','stat':'stat FILE','du':'du FILE',
 'touch':'touch FILE','rm':'rm FILE','mv':'mv FROM TO','cp':'cp FROM TO','cmp':'cmp A B',
 'write':'write FILE TEXT','writeln':'writeln FILE TEXT','append':'append FROM TO','appendln':'appendln FILE TEXT',
 'dd':'dd FROM TO OFFSET COUNT','truncate':'truncate FILE SIZE'},
'Text and pipelines': {
 'cat':'cat [FILE]','wc':'wc [FILE]','grep':'grep [-ivcno] TEXT [FILE]',
 'head':'head [-n N] [FILE]','tail':'tail [-n N] [FILE]','rev':'rev [FILE]','tac':'tac [FILE]',
 'tr':'tr FROM TO [FILE]','sed':'sed s/OLD/NEW/g [FILE]','sort':'sort [-nru] [FILE]',
 'uniq':'uniq [-cd] [FILE]','pump':'pump FILE','lower':'lower [FILE]','upper':'upper [FILE]',
 'tally':'tally [FILE]','cut':'cut -d: -f2 [FILE]','fields':'fields [-dX] LIST [FILE]',
 'table':'table [-n] [-l|-u] LIST [FILE]','basename':'basename PATH','dirname':'dirname PATH',
 'expr':'expr length WORD','printf':'printf FORMAT [ARGS]','test':'test A = B',
 'paste':'paste -sd, [FILE]','nl':'nl -ba -w1 -s: [FILE]','xargs':'xargs [FILE]',
 'fold':'fold -wN [FILE]','strings':'strings [-N] [FILE]','look':'look PREFIX [FILE]',
 'colrm':'colrm START [END] [FILE]','expand':'expand [FILE]','unexpand':'unexpand [FILE]',
 'unix2dos':'unix2dos [FILE]','dos2unix':'dos2unix [FILE]','base32':'base32 [FILE]',
 'base64':'base64 [FILE] or base64 -d SRC > DST','xxd':'xxd -p [FILE] or xxd -r -p SRC > DST','od':'od -An -tx1 -v [FILE]'},
'ROM: run NAME': {'fib':'run fib N','calc':'run calc 7+3','wc':'run wc FILE','cp':'run cp FROM TO'},
'Images: load NAME first': {
 'args':'args [WORDS]','hello':'hello [TEXT]','read':'read FILE','save':'save TEXT',
 'cat':'run cat [FILE]','sum':'run sum DIGIT','copy':'copy FROM TO','grep':'run grep TEXT [FILE]',
 'head':'run head [-n N] [FILE]','stat':'run stat FILE','wc':'wc [FILE]',
 'rcat':'rcat [FILE]','rgrep':'rgrep TEXT [FILE]','rwc':'rwc [FILE]',
 'rsort':'rsort [FILE]','runiq':'runiq [FILE]','rtr':'rtr FROM TO [FILE]'}
}
ROM, IMAGES = list(GROUPS.values())[-2:]
USAGE = {k:v for group in reversed(list(GROUPS.values())) for k,v in group.items()}
def rows(s):
    return wrap(s,32,break_on_hyphens=False)
INDEX = ['End with ;   Try grep -h;']
for title,entries in GROUPS.items():
    INDEX += ['['+title+']', *rows(' '.join(sorted(entries)))]
INDEX += ['Use programs for loaded names.', 'exec needs a host image.', 'run wc uses the ROM version.']
def responses():
    yield ['commands','help'], INDEX
    yield ['programs'], ['[Above: ROM + loaded images]',*INDEX]
    yield ['uname','uname -s'], [SYSTEM]
    yield ['uname -m'], ['rv32i']
    yield ['uname -r'], [VERSION]
    yield ['uname -a'], [SYSTEM+' '+VERSION+' rv32i',RELEASE]
    yield [],rows('Usage: '+USAGE['uname'])
    for name,usage in USAGE.items():
        keys=[name+' -h','help '+name]
        if name in ROM or name in IMAGES:
            if ROM.get(name,IMAGES.get(name))==usage:keys.append('run '+name+' -h')
        lines=rows('Usage: '+usage)
        if name in IMAGES and name not in GROUPS['Files'] and name not in GROUPS['Shell'] and name not in GROUPS['Text and pipelines']:
            lines.append('First: load '+name+';')
        yield keys,lines
    for name,usage in {**IMAGES,**ROM}.items():
        if usage!=USAGE[name]:yield ['run '+name+' -h'],rows('Usage: '+usage)

def emit(g, input_addr, total, scratch):
    # Like the disk device, reserve exact complete lines at launch. A blank
    # guest transaction initializes the session and commits the usual journal.
    # Leave programs intact so the guest still reports live image names.
    mode, first = disk.LIMIT+6,disk.LIMIT+7
    entries=list(responses())
    invalid=next(i for i,(keys,_) in enumerate(entries,1) if not keys)
    dynamic=next(i for i,(keys,_) in enumerate(entries,1) if keys==['programs'])
    def select():
        g.put(mode,0,'SCFS')
        # Unknown uname switches show usage and set exit status 2.
        cond=read(total).gt(6)
        for j,c in enumerate('uname -'):cond=cond.and_(read(input_addr+j).eq(ord(c)))
        g.iff(cond,lambda:g.put(mode,invalid,'SCFS'))
        by_length={}
        for i,(keys,_) in enumerate(entries,1):
            for key in keys:by_length.setdefault(len(key),[]).append((key,i))
        for size,items in by_length.items():
            def match():
                for key,i in items:
                    cond=ex(1)
                    for j,c in enumerate(key):cond=cond.and_(read(input_addr+j).eq(ord(c)))
                    g.iff(cond,lambda:g.put(mode,i,'SCFS'))
            g.iff(read(total).eq(size),match)
        def reserve():
            g.put(first,read(input_addr),'SCFS')
            g.ws(input_addr,0)
        g.iff(disk.pt(mode).and_(disk.pt(mode).ne(dynamic)),reserve)
    def output():
        def publish():
            g.iff(disk.pt(mode).ne(dynamic),lambda:g.ws(input_addr,disk.pt(first)))
            for i,(keys,lines) in enumerate(entries,1):
                def draw():
                    # Allow two rows for four ROM names and three loaded names.
                    start=64 if keys==['programs'] else 0
                    assert len(lines)*32+start<=1536 and max(map(len,lines))<=32
                    data=''.join(line.ljust(32,'\0') for line in lines).encode('ascii')
                    g.ws(scratch,disk.UART+start)
                    for j in range(0,len(data),192):
                        chunk=data[j:j+192]
                        g.code.extend([0x40,len(chunk),*chunk[::-1]])
                        g.loop(len(chunk),50)
                g.iff(disk.pt(mode).eq(i),draw)
            g.ws(disk.STATUS,disk.pt(mode).eq(invalid).mul(2))
        g.iff(disk.pt(mode),publish)
    g.fdef(192,select)
    g.fdef(193,output)
