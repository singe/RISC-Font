"""Emit a one-line printable installer using ordinary shell commands."""
from pathlib import Path
from base64 import b64encode
import re,argparse,sys

def encode(raw,name='vowels',hex_mode=False):
    if name in ('pkg.2','pkg.hex','pkg.b64') or not re.fullmatch('[a-z][a-z0-9_.]{0,6}',name):raise ValueError('expected a short program name')
    if not 1<=len(raw)<=1040:raise ValueError('expected 1 to 1040 bytes')
    temp='pkg.hex' if hex_mode else 'pkg.b64'
    text=raw.hex() if hex_mode else b64encode(raw).decode()
    op='xxd -r -p' if hex_mode else 'base64 -d'
    # Ordinary redirection has a 1,524-byte working buffer. Join two
    # shorter text files with the block device for large hex images.
    lines=[]
    for i in range(0,len(text),96):
        part='pkg.2' if i>=1440 else temp
        lines.append('echo '+text[i:i+96]+(' > ' if i in (0,1440) else ' >> ')+part)
    if len(text)>1440:lines.extend(['append pkg.2 '+temp,'rm pkg.2'])
    return ';'.join(lines+[f'{op} {temp} > {name}',f'chmod +x {name}'])+';'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('--name');p.add_argument('--hex',action='store_true')
    a=p.parse_args()
    sys.stdout.write(encode(a.image.read_bytes(),a.name or a.image.stem,a.hex))
