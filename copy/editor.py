"""Optional stock Qt text widget. The only shortcut saves plain text."""
import sys
from pathlib import Path
from PyQt5.QtGui import QFont,QFontDatabase,QKeySequence,QTextOption
from PyQt5.QtWidgets import QApplication,QFileDialog,QMessageBox,QPlainTextEdit,QShortcut

here=Path(__file__).resolve().parent
app=QApplication(sys.argv)
path=Path(sys.argv[1]) if len(sys.argv)>1 else here/'Pipeline.txt'
font_id=QFontDatabase.addApplicationFont(str(here/'RISCFont-v1.48.1.ttf'))
if font_id<0: raise RuntimeError('Cannot load RISCFont-v1.48.1.ttf')
font=QFont('RISC Font')
font.setHintingPreference(QFont.PreferFullHinting)
font.setPixelSize(40)
w=QPlainTextEdit()
w.setFont(font)
w.setWordWrapMode(QTextOption.WrapAnywhere)
w.setFixedWidth(884)
w.resize(884,571)
w.setWindowTitle('RISC Font v1.48.1 · Awaiting Input · End then Left · Ctrl+S to save a copy')
w.show()
app.processEvents()
w.setPlainText(path.read_bytes().decode('utf-8'))

def save_copy():
    name,_=QFileDialog.getSaveFileName(w,'Save UTF-8 text',str(path.with_name('Session.txt')),'Text (*.txt)')
    if name:
        try: Path(name).write_bytes(w.toPlainText().encode('utf-8'))
        except OSError as error: QMessageBox.warning(w,'Save failed',str(error))

shortcut=QShortcut(QKeySequence.Save,w)
shortcut.activated.connect(save_copy)
raise SystemExit(app.exec_())
