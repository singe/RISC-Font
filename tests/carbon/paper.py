"""Opaque Unicode transport. The face supplies and consumes all payload symbols."""
from repo_paths import CARBON, TESTS
from native import Session,outline,parts,run,display,here,C,P,fn
from kernel.checkpoint import SAVE,NEXT,ACCEPT,VERSION,END,BASE
from pathlib import Path
font=here/'Carbon136.ttf'
lookup=fn('FT_Get_Char_Index',C.c_uint,P,C.c_ulong)
def transfer(s,cp):
    gid=lookup(s.face,cp)
    if not gid:raise ValueError('Unknown symbol')
    return outline(s,[gid]).points
def save(s):
    out=[]
    for i in range(36):
        p=transfer(s,NEXT if i else SAVE)
        n=p[0].y
        if not n:
            if out and ord(out[-1])==END:return ''.join(out)
            break
        if not 1<=n<6000:break
        out.extend(chr(p[j].y) for j in range(1,n+1))
    raise ValueError('Incomplete export')
def restore(doc,path=font):
    s=Session(path)
    try:
        if not 1<=len(doc)<=47000:raise ValueError('Invalid checkpoint length')
        for c in doc:
            cp=ord(c)
            if not (VERSION<=cp<=END or BASE<=cp<BASE+4096):raise ValueError('Unknown checkpoint character')
            transfer(s,cp)
        if transfer(s,ACCEPT)[0].y!=1:raise ValueError('Checkpoint rejected')
        return s
    except BaseException:
        s.close();raise
def execute(s,commands):
    groups,screen=parts(commands)
    for c,g in zip(commands,groups):
        if not run(s,g):raise ValueError('Command failed: '+c)
    return display(s,screen)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--open',type=Path)
    p.add_argument('--save',type=Path)
    p.add_argument('commands',nargs='*',help='One argument per command, without semicolon')
    a=p.parse_args()
    with (restore(a.open.read_bytes().decode()) if a.open else Session(font)) as s:
        if a.commands:print('\n'.join(execute(s,a.commands)).rstrip())
        if a.save:a.save.write_bytes(save(s).encode())
