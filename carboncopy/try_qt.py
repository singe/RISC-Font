"""Minimal stock text widget. No input handler or answer generation."""
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont, QFontDatabase,QTextOption
app=QApplication([])
loaded=QFontDatabase.addApplicationFont(str(Path(__file__).with_name('CarbonCopy113.ttf')))
if loaded < 0: raise RuntimeError('Font unavailable')
widget=QPlainTextEdit()
font=QFont("RISC Font Carbon Copy")
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
widget.setFont(font)
widget.setWordWrapMode(QTextOption.WrapAnywhere)
widget.setFixedWidth(884)
widget.resize(884,740)
widget.setWindowTitle('Carbon Copy • type after the dot and finish with ; • Use next empty dot')
widget.setPlainText(Path(__file__).with_name('Prompts.txt').read_text(encoding='utf-8'))
cursor=widget.textCursor()
cursor.setPosition(1)
widget.setTextCursor(cursor)
widget.show()
raise SystemExit(app.exec_())
