"""Turn an RFX4 executable into one printable line for RISC Font v1.37."""
import argparse,re,struct,sys
from pathlib import Path

def encode(name,raw):
    if not re.fullmatch('[a-z][a-z0-9_]{0,6}',name):raise ValueError('invalid guest name')
    if not 20<=len(raw)<=1040:raise ValueError('bad image length')
    magic,size,text,entry=struct.unpack_from('<4sIII',raw)
    if not (magic==b'RFX4' and len(raw)==16+size and entry<text<=size and not (entry|text|size)&3):
        raise ValueError('invalid RFX4 header')
    check=0
    for byte in raw:check=(33*check+byte)&65535
    chunks=''.join('data '+raw[i:i+55].hex()+';' for i in range(0,len(raw),55))
    return f'install {name};{chunks}commit {check:04x};'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('--name')
    a=p.parse_args()
    sys.stdout.write(encode(a.name or a.image.stem,a.image.read_bytes()))
