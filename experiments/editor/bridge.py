"""Optional Qt shaper -> variation-axis transport. No guest emulation."""
from pathlib import Path
import sys
from PyQt5.QtGui import QFontDatabase,QFont,QTextLayout,QImage,QPixmap
from PyQt5.QtWidgets import QApplication,QWidget,QLabel,QLineEdit,QVBoxLayout,QCheckBox
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from terminal.render import C,P,fn,Session,check,var,load,FaceRec,Slot,render

FONT=Path(__file__).with_name('RISC-Font-v1.4.ttf')
name_of=fn('FT_Get_Glyph_Name',C.c_int,P,C.c_uint,P,C.c_uint)

class Transport:
    def __init__(self):
        if QFontDatabase.addApplicationFont(str(FONT))<0:raise RuntimeError('Missing editor font')
        self.font=QFont('RISC Font Editor 14')
        self.font.setPixelSize(40)
        self.face=Session(FONT)
    def unpack(self,text):
        # The shaper is responsible for recognising echo, including its terminator.
        layout=QTextLayout(text,self.font)
        layout.beginLayout()
        line=layout.createLine()
        if line.isValid():line.setLineWidth(10000)
        layout.endLayout()
        names=[]
        for run in layout.glyphRuns():
            if run.rawFont().familyName()!=self.font.family():return None
            for gid in run.glyphIndexes():
                buf=C.create_string_buffer(64)
                check(name_of(self.face.face,gid,buf,64))
                names.append(buf.value.decode())
        if not names or names[0]!='beginEcho' or names[-1]!='endEcho':return None
        if not all(n.startswith('out') for n in names[1:-1]):return None
        return bytes(int(n[3:],16) for n in names[1:-1])
    def send(self,arg,count=False):
        # Literal quoting for the guest shell; the bridge never counts or echoes.
        if not 1<=len(arg)<=32 or any(c<32 or c>126 for c in arg):raise ValueError('1–32 printable ASCII bytes')
        single=b"'" + arg.replace(b"'",b"'\\''") + b"'"
        double=b'"' + arg.replace(b'\\',b'\\\\').replace(b'"',b'\\"').replace(b'$',b'\\$') + b'"'
        raw=b'echo '+min((single,double),key=len)+(b" | wc" if count else b"")
        if len(raw)>128:raise ValueError('Quoted command exceeds 128 bytes')
        raw=raw.ljust(128,b'\0')
        coords=(C.c_long*64)(*((a*128+b)<<16 for a,b in zip(raw[::2],raw[1::2])))
        face=self.face.face
        check(var(face,64,coords))
        check(load(face,0xe000,128))
        ptr=C.cast(face,C.POINTER(FaceRec)).contents.glyph
        slot=C.cast(ptr,C.POINTER(Slot)).contents
        p=slot.outline.points
        lit=[max(p[i+j].y for j in range(4))>min(p[i+j].y for j in range(4)) for i in range(0,4480,4)]
        check(render(ptr,0))
        bm=slot.bitmap
        image=QImage(C.string_at(bm.buffer,bm.pitch*bm.rows),bm.width,bm.rows,bm.pitch,QImage.Format_Grayscale8).copy()
        return image,lit

if __name__=='__main__':
    app=QApplication([])
    bridge=Transport()
    w=QWidget();w.setWindowTitle('RISC Font 1.3 | assisted whole-argument test')
    layout=QVBoxLayout(w)
    field=QLineEdit();field.setPlaceholderText('$echo type a new phrase;')
    wc=QCheckBox('Pipe to wc in the guest')
    result=QLabel();result.setMinimumSize(800,60)
    for item in (field,wc,result):layout.addWidget(item)
    def update():
        result.clear()
        arg=bridge.unpack(field.text())
        if arg is None:return
        try:image,_=bridge.send(arg,wc.isChecked())
        except ValueError as ex:result.setText(str(ex));return
        result.setPixmap(QPixmap.fromImage(image))
    field.textChanged.connect(update);wc.toggled.connect(update)
    w.show();sys.exit(app.exec_())
