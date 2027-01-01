"""Embed a built font, stock FreeType bridge WASM, and raw RFX4 examples.
No guest interpreter, shell parser or command execution in this builder."""
import argparse,base64,hashlib,json
from pathlib import Path
from fontTools.ttLib import TTFont
ROOT=Path(__file__).resolve().parent.parent
def build(out):
    web=ROOT/'web';font_path=ROOT/'terminal/RISC-Font-v10.ttf'
    font=font_path.read_bytes();wasm=(web/'freetype-risc.wasm').read_bytes();b64=lambda b:base64.b64encode(b).decode()
    payloads={p.parent.name+'/'+p.name:b64(p.read_bytes()) for p in sorted([*ROOT.glob('userland/payloads/*.rfx'),*ROOT.glob('userland/utilities/*.rfx'),*ROOT.glob('userland/named/*.rfx')])}
    with TTFont(font_path) as f:prep=f.reader.tables['prep'].length
    page=(web/'page.template.html').read_text()
    replacements={'@@FONT@@':b64(font),'@@WASM@@':b64(wasm),'@@PAYLOADS@@':json.dumps(payloads),'@@BRIDGE@@':(web/'bridge.c').read_text(),'@@FONTLEN@@':str(len(font)),'@@WASMLEN@@':str(len(wasm)),'@@SHA256@@':hashlib.sha256(font).hexdigest(),'@@PREPLEN@@':f'{prep:,}'}
    for marker,data in replacements.items():
        assert marker in page,marker
        page=page.replace(marker,data)
    out.write_text(page)
    print(out,out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'terminal/demo.html');a=p.parse_args();build(a.output)
