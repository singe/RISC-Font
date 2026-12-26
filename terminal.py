"""Interactive transcript replay frontend; interprets only 5x7 pixel patterns,
not commands. All guest code, mutable state and display originate in the font."""
from render import Session
from bits import rows,PAT
COLS,ROWS=32,4
PATTERNS={tuple(bool(r&(1<<(4-k))) for r in rows(c) for k in range(5)):chr(c).upper() for c in map(ord,PAT)}
def show(lit):
    for r in range(ROWS):
        print(''.join(PATTERNS.get(tuple(lit[(r*COLS+c)*35:(r*COLS+c+1)*35]),'?') for c in range(COLS)).rstrip())
def main():
    print('RISC.ttf v0.5  |  Font-only RV32I guest')
    print('Enter guest commands. Host controls: :reset or :quit. Replay limit: 128 ASCII bytes.')
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--payload',type=Path)
    a=p.parse_args();payload=a.payload.read_bytes() if a.payload else b''
    if len(payload)>1040:p.error('payload exceeds 1040 bytes')
    print('Payload:',str(a.payload) if a.payload else 'none (use :payload PATH)')
    transcript=''
    with Session() as font:
        while True:
            try:cmd=input('risc> ')
            except (EOFError,KeyboardInterrupt):print();break
            if cmd==':quit':break
            if cmd==':reset':transcript='';print('Transcript reset.');continue
            if cmd.startswith(':payload '):
                try:
                    new=Path(cmd[9:].strip()).read_bytes()
                    if len(new)>1040:raise ValueError('payload exceeds 1040 bytes')
                except (OSError,ValueError) as e:print(e);continue
                payload=new;transcript='';print(f'Payload set: {len(new)} bytes; transcript reset.');continue
            if not cmd:continue
            proposed=(transcript+';' if transcript else '')+cmd
            try:encoded=proposed.encode('ascii')
            except UnicodeError:print('ASCII only.');continue
            if len(encoded)>128:print('128-byte transcript limit; :reset to begin a new guest session.');continue
            try:
                _,lit,ms,v=font.draw(proposed,payload=payload)
            except Exception as ex:print('Renderer rejected input:',ex);continue
            transcript=proposed
            print('--- replayed guest screen ---')
            show(lit)
            print(f'[{len(encoded)}/128 input bytes | FreeType {ms:.1f} ms]')
if __name__=='__main__':main()
