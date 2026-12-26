"""Checkpoint transport terminal: all guest commands execute in the font."""
from render import Session
from bits import rows,PAT
from pathlib import Path
import argparse
COLS,ROWS=32,4
PATTERNS={tuple(bool(r&(1<<(4-k))) for r in rows(c) for k in range(5)):chr(c).upper() for c in map(ord,PAT)}
def show(lit):
    for r in range(ROWS):
        line=''.join(PATTERNS.get(tuple(lit[(r*COLS+c)*35:(r*COLS+c+1)*35]),'?') for c in range(COLS)).rstrip()
        if line:print(line)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--payload',type=Path);p.add_argument('--state',type=Path)
    a=p.parse_args();payload=a.payload.read_bytes() if a.payload else b''
    if len(payload)>1040:p.error('payload exceeds 1040 bytes')
    checkpoint=None
    print('RISC.ttf v0.9 | Persistent font-only RV32I guest')
    print('128 ASCII bytes per render; no transcript replay. Up to 3 pipeline stages; 3 named executable slots plus an unnamed image.')
    print('Guest scripting: quotes, $name, $?, &&, ||, source FILE; 128-byte transcript and bounded execution.')
    print('Host controls: :payload PATH (or - to clear), :save PATH, :restore PATH, :reset, :quit')
    with Session() as font:
        if a.state:
            _,lit,_,_,checkpoint=font.exchange('',checkpoint=a.state.read_bytes())
            if checkpoint is None:
                show(lit);p.error('guest rejected checkpoint')
        while True:
            try:cmd=input('risc> ')
            except (EOFError,KeyboardInterrupt):print();break
            if cmd==':quit':break
            if cmd==':reset':checkpoint=None;print('Session reset.');continue
            if cmd.startswith(':payload '):
                if cmd[9:].strip()=='-':
                    payload=b'';print('Payload input cleared. Installed guest executables and session preserved.');continue
                try:
                    new=Path(cmd[9:].strip()).read_bytes()
                    if len(new)>1040:raise ValueError('payload exceeds 1040 bytes')
                except (OSError,ValueError) as e:print(e);continue
                payload=new;print(f'Payload selected: {len(new)} bytes. Session preserved; use load or load NAME to install an executable.');continue
            if cmd.startswith(':save '):
                if checkpoint is None:print('No committed checkpoint.');continue
                try:Path(cmd[6:].strip()).write_bytes(checkpoint);print(f'Saved {len(checkpoint)} opaque bytes.')
                except OSError as e:print(e)
                continue
            if cmd.startswith(':restore '):
                try:
                    _,lit,_,_,new=font.exchange('',checkpoint=Path(cmd[9:].strip()).read_bytes())
                    if new is None:show(lit);print('Checkpoint rejected; previous session preserved.')
                    else:checkpoint=new;print('Session restored.')
                except (OSError,ValueError,RuntimeError) as e:print('Restore rejected:',e)
                continue
            if not cmd:continue
            try:_,lit,ms,v,new=font.exchange(cmd,payload=payload,checkpoint=checkpoint)
            except (UnicodeError,ValueError,RuntimeError) as ex:print('Renderer rejected input; session preserved:',ex);continue
            show(lit)
            if new is None:print('No checkpoint committed; previous session preserved.')
            else:checkpoint=new
            print(f'[{ms:.1f} ms | {len(checkpoint or b"")} checkpoint bytes]')
if __name__=='__main__':main()
