"""Checkpoint transport terminal: all guest commands execute in the font."""
from repo_paths import ROOT
if __package__:
    from .render import Session
else:
    from render import Session
from font.bits import rows,PAT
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
    p.add_argument('--step',action='store_true',help='leave newly started jobs paused');a=p.parse_args();payload=a.payload.read_bytes() if a.payload else b''
    if len(payload)>1040:p.error('payload exceeds 1040 bytes')
    checkpoint=None;pending=False
    print('RISC.ttf v1.0 | Persistent font-only RV32I guest')
    print('128 ASCII bytes per render; no transcript replay. Up to 3 pipeline stages; 3 named executable slots plus an unnamed image.')
    print('Guest scripting: quotes, $name, $?, &&, ||, source FILE; 128-byte transcript and bounded execution.')
    print('Guest jobs: batch FILE, batch -, resume, cancel; 384-byte script payload.')
    print('Host controls: :script PATH, :step, :continue, :cancel, :payload PATH, :save PATH, :restore PATH, :reset, :quit')
    def render_once(cmd, raw=b"", cp=None):
        with Session() as font:
            result=font.exchange(cmd,payload=raw,checkpoint=cp)
            return (*result,font.pending)
    def exchange(cmd, raw=b''):
        nonlocal checkpoint,pending
        try:_,lit,ms,v,new,is_pending=render_once(cmd,raw,checkpoint)
        except (UnicodeError,ValueError,RuntimeError) as ex:print('Renderer rejected input; session preserved:',ex);return False
        show(lit)
        if new is None:print('No checkpoint committed; previous session preserved.');return False
        checkpoint=new;pending=is_pending
        print(f'[{ms:.1f} ms | {len(checkpoint)} checkpoint bytes'+(' | pending job' if pending else '')+']')
        return True
    def drive():
        try:
            for _ in range(1024):
                if not pending or not exchange('resume'):break
            if pending:print('Job paused at last committed boundary. :continue or :cancel.')
        except KeyboardInterrupt:print('Job paused at last committed boundary.')
    if a.state:
        _,lit,_,_,checkpoint,is_pending=render_once('',cp=a.state.read_bytes())
        if checkpoint is None:
            show(lit);p.error('guest rejected checkpoint')
        pending=is_pending
        if pending:print('Pending job restored. :continue or :step.')
    while True:
        try:cmd=input('risc> ')
        except (EOFError,KeyboardInterrupt):print();break
        if cmd==':quit':break
        if cmd==':reset':checkpoint=None;pending=False;print('Session reset.');continue
        if cmd==':step':
            if pending:exchange('resume')
            else:print('No pending job.')
            continue
        if cmd==':continue':
            if pending:drive()
            else:print('No pending job.')
            continue
        if cmd==':cancel':
            if pending:exchange('cancel')
            else:print('No pending job.')
            continue
        if cmd.startswith(':script '):
            try:raw=Path(cmd[8:].strip()).read_bytes()
            except OSError as e:print(e);continue
            if not 1<=len(raw)<=384:print('Script must be 1–384 ASCII bytes.');continue
            was_pending=pending
            if exchange('batch',raw) and pending and not was_pending and not a.step:drive()
            continue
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
                _,lit,_,_,new,is_pending=render_once('',cp=Path(cmd[9:].strip()).read_bytes())
                if new is None:show(lit);print('Checkpoint rejected; previous session preserved.')
                else:checkpoint=new;pending=is_pending;print('Session restored.'+(' Pending job; :continue or :step.' if pending else ''))
            except (OSError,ValueError,RuntimeError) as e:print('Restore rejected:',e)
            continue
        if not cmd:continue
        was_pending=pending
        if exchange(cmd,payload) and pending and not was_pending and not a.step:drive()
if __name__=='__main__':main()
