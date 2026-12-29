from pathlib import Path
import base64,hashlib,os,json,html
os.chdir(Path(__file__).resolve().parent)
font=Path('../copy/Copy1361.ttf').read_bytes()
assert hashlib.sha256(font).hexdigest()=='0f3adafcbf0aeea7436865f2470a0c19d19acab99e299073c0bd7bf547704a87'
def enc(b):return base64.b64encode(b).decode()
def build(path,font,blank,example,cursor,width,px):
    config=dict(font=enc(font),module=enc(Path('layout.wasm').read_bytes()),blank=blank,example=example,
                prefix=blank[:cursor],suffix=blank[cursor:],trailing=len(blank)-cursor,width=width,px=px)
    out=Path('page.html').read_text()
    for key,value in dict(ASSETS=json.dumps(config).replace('<',r'\u003c'),
       JS=Path('runtime.js').read_text()+Path('editor.js').read_text(),
       LICENSE=html.escape('\n'.join(Path('../browser/'+k+'-LICENSE').read_text() for k in ['HarfBuzz','FreeType']))).items():
        out=out.replace('@@'+key+'@@',value)
    Path(path).write_text(out)
if __name__=='__main__':
    build('Proof.html',font,Path('../copy/Prompts.txt').read_text(),Path('../copy/Pipeline.txt').read_text(),1,840,40)
