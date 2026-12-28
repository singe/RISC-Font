"""Distinct 32-cell rows and exact boundary workloads."""
def wrap(text):
    return [text[i:i+32].rstrip() for i in range(0,len(text),32)]
def volume():
    # 15*96 + 84 = 1524 bytes, 48 visible rows.
    rows=[f'{i:02d}'+chr(65+i%26)*(30 if i%3!=2 else (17 if i==47 else 29)) for i in range(48)]
    commands=['echo '+''.join(rows[i:i+3])+' >> f' for i in range(0,48,3)]
    assert sum(len(c)-9 for c in commands)==1524
    return commands,rows

def processing():
    commands,rows=volume()
    return [(cmd,[]) for cmd in commands]+[
        ('wc f',['16 16 1524']),('grep -c V f',['2']),
        ('sed s/V/Z/g f > g',[]),('wc g',['16 16 1524']),
        ('cat g',sum((wrap(''.join(rows[i:i+3]).replace('V','Z')) for i in range(0,48,3)),[]))]

def pipeline():
    return [(c,[]) for c in volume()[0]]+[
        ('cat f | grep V | wc',['2 2 180']),
        ('cat f | grep 47 | wc',['1 1 84']),
        ('cat f | grep -v V | wc',['14 14 1344']),
        ('cat f | wc',['16 16 1524']),
        ('cat f | grep xyz | wc',['0 0 0']),
        ('status',['0'])]

def pressure():
    commands,rows=volume()
    return [(c,[]) for c in commands]+[
        ('cat f | grep V | cat',rows[21:24]+rows[45:48]),
        ('status',['0']),
        ('cat f | grep -v xyz | cat',rows),
        ('cat f | grep 47 | cat',rows[-3:]),
        ('cat f | grep xyz | cat',[]),
        ('status',['0'])]

def context_pairs():
    commands,rows=volume()
    source=b''.join((c[5:-5]+'\n').encode() for c in commands)
    assert len(source)==1524
    return [(c,[]) for c in commands]+[
        ('pump f | tally',[f'{len(source)} {sum(source)}']),
        ('status',['0']),
        ('pump f | lower',[r.lower() for r in rows]),
        ('pump f | tally',[f'{len(source)} {sum(source)}']),
        ('status',['0'])]

def round_robin():
    commands,_=volume()
    source=b''.join((c[5:-5]+'\n').encode() for c in commands)
    assert len(source)==1524
    transformed=f'{len(source)} {sum(source.lower())}'
    return [(c,[]) for c in commands]+[
        ('pump f | lower | tally',[transformed]),
        ('status',['0']),
        ('pump f | tally',[f'{len(source)} {sum(source)}']),
        ('pump f|lower|tally',[transformed]),
        ('status',['0'])]

def common_file():
    # First literal straddles a 64-byte read. Last ends directly before final LF.
    cmds,_=volume()
    lines=[c[5:-5] for c in cmds]
    for line,pos,word in [(0,62,'HeLLo'),(7,31,'HELLO'),(15,78,'hELLo')]:
        s=lines[line]
        lines[line]=s[:pos]+word+s[pos+len(word):]
    src=''.join(s+'\n' for s in lines).encode()
    assert len(src)==1524
    return ['echo '+s+' >> f' for s in lines],src

def cut_file():
    # Four five-letter fields repeat. A third delimiter falls exactly at
    # the end of the first 64-byte read of the first record.
    cmds,_=volume()
    lines=[]
    for i,cmd in enumerate(cmds):
        s=cmd[5:-5]
        label=('AMBER','CORAL','OLIVE','AZURE')[i%4]
        lines.append(s[:2]+':'+label+':'+s[9:63]+':'+s[64:])
    data=('\n'.join(lines)+'\n').encode()
    assert len(data)==1524 and data[63]==58
    return ['echo '+s+' >> f' for s in lines],data

def cabinet():
    cmds,rows=volume()
    # 11 lines of 96 bytes doubled, then 32 independent 11-block files.
    jobs=[(s,[]) for s in cmds[:11]]+[('cp f a',[]),('append f a',[]),('cp a f',[])]
    names=['a','f']+[f'x{i:02}' for i in range(30)]
    jobs.extend(('cp a '+s,[]) for s in names[2:])
    assert len(jobs)==44
    jobs.extend([('df',['TOTAL USED FREE','67584 67584 0']),('fsck',['OK'])])
    jobs.extend((f'cmp a {s}',['SAME']) for s in names[-12:])
    jobs.extend([('stat x29',['x29 2112 11']),('du x29',['2112']),('touch more',['DIR FULL']),
                 ('truncate x29 2113',['DISK FULL']),('status',['1']),('cmp f x29',['SAME']),('fsck',['OK'])])
    assert sum((len(cmd)+28)//29 for cmd,_ in jobs)<=101
    return jobs,names,b''.join((c[5:-5]+'\n').encode() for c in cmds[:11])*2
