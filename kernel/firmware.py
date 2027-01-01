"""Two-pass assembler/linker for the RV32I resident filters. C stages are linked separately."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
reg={name:i for i,name in enumerate('zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6'.split())}
labels=dict(token=0xfa0,find=0x620,putc=0x5d8,putu=0x12ac,write=0x1a70,puts=0x56c,
            resume=0x70c,done=0xed8)
def encode(pc,op,*args):
    def value(s):
        if s in labels:return labels[s]
        if s.startswith("'"):return ord(s[1])
        return int(s,0)
    def delta(bits):
        n=value(args[-1])-pc
        if bits==21:assert -32768<=n<=32767,(pc,args,n)
        assert n%4==0 and -(1<<(bits-1))<=n<(1<<(bits-1))
        return n
    def imm():
        n=value(args[-1]);assert -2048<=n<=2047
        return n&4095
    if op=='hi':return encode(pc,'lui',args[0],str((value(args[1])+2048)>>12))
    if op=='lo':return encode(pc,'addi',args[0],args[0],str((value(args[1])+2048)%4096-2048))
    if op in ('j','call'):
        n=delta(21)
        return ((n>>20&1)<<31)|((n>>1&1023)<<21)|((n>>11&1)<<20)|(n&0xff000)|((op=='call')<<7)|111
    if op=='sltu':return reg[args[2]]<<20|reg[args[1]]<<15|3<<12|reg[args[0]]<<7|51
    if op=='jalr':return imm()<<20|reg[args[1]]<<15|reg[args[0]]<<7|103
    if op=="pagebreak":return 0x00100073
    if op=='ret':return 0x8067
    d=reg[args[0]]
    if op=='lui':return value(args[1])<<12|d<<7|55
    if op=='li':return encode(pc,'addi',args[0],'zero',args[1])
    if op=='mv':return encode(pc,'addi',*args,'0')
    a=reg[args[1]]
    br={'beq':0,'bne':1,'blt':4,'bge':5,'bltu':6,'bgeu':7}
    if op in br:
        n=delta(13)
        return ((n>>12&1)<<31)|((n>>5&63)<<25)|a<<20|d<<15|br[op]<<12|((n>>1&15)<<8)|((n>>11&1)<<7)|99
    if op in ('sb','sw'):
        n=imm()
        return (n>>5)<<25|d<<20|a<<15|(2 if op=='sw' else 0)<<12|(n&31)<<7|35
    low=a<<15|d<<7
    if op in ('lw','lbu'):return imm()<<20|low|(2 if op=='lw' else 4)<<12|3
    if op in ('addi','slli','andi','ori'):return imm()<<20|low|dict(addi=0,slli=1,andi=7,ori=6)[op]<<12|19
    assert op in ('add','sub')
    return (int(op=='sub')<<30)|reg[args[2]]<<20|low|51
programs=sorted(p.stem for p in (root/'userland/tasks').glob('*.ll'))
ctasks=sorted(p.stem for p in (root/'userland/tasks').glob('*.c'))
if set(programs).intersection(ctasks) or set(ctasks).intersection('cat grep wc head tail rev tac tr'.split()):raise ValueError('duplicate stage name')
programs=sorted(set(programs+ctasks))
operands={'basename','dirname','test','printf','expr'}
def registry(stages=False):
    # Generate exact command token matching in guest instructions.
    code=['resolve:', 'li a2 0', 'li a6 1']
    if stages:
        # Private token emitted only after path and image validation.
        code.extend(['lbu t0 a0 0','li t1 9','bne t0 t1 resident',
                     'addi a1 a0 1','li a6 0','hi t2 disk_stage','lo t2 disk_stage','ret','resident:'])
    entries={name:name for name in programs if name not in ctasks or name=='cut'}
    entries.update(cat='pump',grep='streamgrep',wc='streamwc',head='takehead',tail='taketail',rev='reverse',tac='backlines',tr='translate')
    entries.update({name:name for name in ctasks if name not in entries})
    for i,(name,address) in enumerate(entries.items()):
        assert name.isalnum() and name[0].isalpha() and name.isascii() and name.islower()
        miss='miss'+str(i)
        for j,c in enumerate(name):
            code.extend([f'lbu t0 a0 {j}',f'li t1 {ord(c)}',f'bne t0 t1 {miss}'])
        code.extend([f'addi a1 a0 {len(name)}','lbu t0 a1 0',
                     *(['li a2 1'] if name in ('cat','wc','grep','head') else []),
                     *(['li a6 2'] if name in operands else [] if name in ctasks else ['li a6 0']),
                     f'hi t2 {address}',f'lo t2 {address}','j checkend',miss+':'])
    return '\n'.join(code+['missend:','li t2 0','ret','checkend:','beq t0 zero resolved','li t1 32','bne t0 t1 missend','resolved:','ret'])
from kernel.paging_plan import catalogue
table,apps=catalogue(root/'userland/tasks',ctasks)
def build(out,path_code=None):
    data=bytearray((root/'terminal/rom.bin').read_bytes())
    manifest=json.loads((root/'terminal/rom-manifest.json').read_text())
    assert hashlib.sha256(data).hexdigest()=='624abb1e578c0c8537a1bdb4157646dd03dba4712d1d9633874cf600701fc0e5'
    # At command() dispatch s0 holds the command name and [sp] the argument tail.
    assert struct.unpack_from('<I',data,0x708)[0]==0x00044503
    data.extend(bytes(0x7800-len(data)))
    labels['entry']=len(data)
    code=[]
    jobs=(here/'jobs.S').read_text()
    scheduler=(here/'scheduler.S').read_text()
    extensions=[]
    if path_code:
        extensions=[path_code.read_text(),path_code.with_name('stage.S').read_text(),
                    path_code.with_name('foreground.S').read_text()]
        # Keep the historical carbon ROM unchanged without the overlay.
        def inject(source,old,new):
            assert source.count(old)==1,old
            return source.replace(old,new)
        args=path_code.with_name('stage_args.S').read_text()
        jobs=inject(jobs,'legacyargs:', 'legacyargs:\n'+args)
        guard='validate_stage:\nlw t1 t0 4'
        jobs=inject(jobs,guard,guard+'\nhi t2 disk_stage\nlo t2 disk_stage\nbeq t1 t2 safe_stage')
        # Select the incoming image while PC is still in resident code.
        scheduler=inject(scheduler,'lw sp a1 0', """lw sp a1 0
lui t0 5
lw t1 t0 -1408
lui t0 36
sb t1 t0 129""")
        # The extra code takes this jump beyond the emulator's signed 16-bit displacement.
        scheduler=inject(scheduler,'j 0xf28','lui t0 1\njalr zero t0 -216')
    sources=[(here/'filters.S').read_text(),jobs,scheduler,(here/'streams.S').read_text(),
             registry(bool(path_code)),(here/'tools.S').read_text(),*extensions]
    for line in '\n'.join(sources).splitlines():
        line=line.partition('#')[0].strip()
        if not line:continue
        if line.endswith(':'):
            assert line[:-1] not in labels
            labels[line[:-1]]=0x7800+4*len(code)
        else:code.append(line.split())
    images=[]
    cursor=0x7800+4*len(code)
    for name in programs:
        raw=(root/'userland/tasks'/(name+'.bin')).read_bytes()
        assert raw and len(raw)%4==0
        if name in ctasks:
            (out/(name+'.bank')).write_bytes(raw)
            labels[name]=apps[name]['id']
            continue
        labels[name]=cursor
        images.append(raw)
        manifest['exec_regions'].append(dict(name=name,start=cursor,size=len(raw)))
        cursor+=len(raw)
    struct.pack_into('<I',data,0x708,encode(0x708,'j','entry'))
    for args in code:
        try:data.extend(struct.pack('<I',encode(len(data),*args)))
        except Exception:print(args);raise
    # Relocate 32 virtual file records. The variable loop still ends at
    # state+84. The following file loop starts in the new memory bank.
    def patch(pc,line):
        struct.pack_into('<I',data,pc,encode(pc,*line.split()))
    for pc,line in {
        0x1a0:'lui s0 16',0x1a4:'lui s1 28',0x1a8:'lui s3 2',0x678:'j checksize',
        0x1cc:'addi s0 s0 1536',0x648:'lui s3 16',0x64c:'lui s4 28',
        0x68c:'addi s3 s3 1536',0x6c18:'lui s0 16',0x6c1c:'lui s1 28',
        0x6c4c:'addi s0 s0 1536',0x1498:'li a2 1524',0x19fc:'li a0 1524',
        # dispatch: initialise the chosen pipe, then consume its descriptor
        0x1fa4:'j jobsingle',0x205c:'j probe',0x20dc:'j planpipe',0x2110:'j runstage',
        0x580:'j textcap',0x5e8:'j charcap',0x1aa0:'j streamcap',
        0x1a84:'li a2 1524',0x1abc:'j transmit',0x6d14:'j scriptcap'
    }.items():patch(pc,line)
    if path_code:
        # Ordinary RiscAPI.syscall. Scheduled stages retain their own dispatcher.
        assert struct.unpack_from('<I',data,0x249c)[0]==0x16c4
        struct.pack_into('<I',data,0x249c,labels['terminal_call'])
        # The new routine is outside the signed 16-bit JAL range of
        # this VM. Replace the old validname call with LUI and JALR.
        patch(0x630,'hi t0 path_find')
        patch(0x634,'jalr zero t0 '+str((labels['path_find']+2048)%4096-2048))
        # Replace address calculations in fs_call, preserving bytes_copy,
        # descriptor modes, cursor updates and the length high-water mark.
        for pc,target in [(0x19cc,'fd_read'),(0x1a10,'fd_write'),(0x196c,'fd_seek')]:
            patch(pc,'hi t0 '+target)
            patch(pc+4,'jalr ra t0 '+str((labels[target]+2048)%4096-2048))
        patch(0x19fc,'lui a0 2')
        patch(0x1974,'li zero 0')
    for image in images:data.extend(image)
    assert len(data)<=0xc000,hex(len(data))
    manifest['exec_regions'].append(dict(name='busytype',start=0x7800,size=len(code)*4))
    manifest.update(rom_size=len(data),sha256=hashlib.sha256(data).hexdigest())
    (out/'rom.bin').write_bytes(data)
    (out/'manifest.json').write_text(json.dumps(manifest))
    subprocess.run([sys.executable,'font/build_font.py',*(['--path-port'] if path_code else []),'--division','--cabinet','--vm','--paging','--banks','--compact','--room','--contexts','--stream-workspace','--pool-report',str(out/'pool.json'),'--guest',str(out/'rom.bin'),'--manifest',str(out/'manifest.json'),'--output',str(out/'base.ttf')],cwd=root,check=True)
