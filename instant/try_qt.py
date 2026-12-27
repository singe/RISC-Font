"""Minimal stock text widget. No input handler or answer generation."""
from pathlib import Path
import sys
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont, QFontDatabase,QTextOption
app=QApplication([])
loaded=QFontDatabase.addApplicationFont(str(Path(__file__).with_name('InstantReplay116.ttf')))
if loaded < 0: raise RuntimeError('Font unavailable')
widget=QPlainTextEdit()
font=QFont("RISC Font Instant Replay")
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
widget.setFont(font)
widget.setWordWrapMode(QTextOption.WrapAnywhere)
widget.setFixedWidth(884)
widget.resize(884,740)
widget.setWindowTitle('Instant Replay • type continuously at the top • finish each command with ;')
widget.setPlainText(Path(__file__).with_name('Import.txt' if '--import' in sys.argv else 'Prompts.txt').read_text(encoding='utf-8'))
cursor=widget.textCursor()
cursor.setPosition(1)
widget.setTextCursor(cursor)
widget.show()
raise SystemExit(app.exec_())
