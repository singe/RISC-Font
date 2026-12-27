"""Minimal stock text widget. No input handler or answer generation."""
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont, QFontDatabase
app=QApplication([])
loaded=QFontDatabase.addApplicationFont(str(Path(__file__).with_name('PaperTrail111.ttf')))
if loaded < 0: raise RuntimeError('Font unavailable')
widget=QPlainTextEdit()
font=QFont("RISC Font Paper Trail")
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
widget.setFont(font)
widget.setLineWrapMode(QPlainTextEdit.NoWrap)
widget.resize(866,740)
widget.setWindowTitle('Paper Trail • type after $ and finish with ; • Down then End for next prompt')
widget.setPlainText(Path(__file__).with_name('Prompts.txt').read_text(encoding='utf-8'))
cursor=widget.textCursor()
cursor.movePosition(cursor.EndOfBlock)
widget.setTextCursor(cursor)
widget.show()
raise SystemExit(app.exec_())
