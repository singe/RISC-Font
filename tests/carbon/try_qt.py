"""Minimal stock text widget. No input handler or answer generation."""
from repo_paths import CARBON, TESTS
from pathlib import Path
import sys
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont, QFontDatabase,QTextOption
app=QApplication([])
loaded=QFontDatabase.addApplicationFont(str(CARBON/('Carbon136.ttf')))
if loaded < 0: raise RuntimeError('Font unavailable')
widget=QPlainTextEdit()
font=QFont("RISC Font Carbon Paper")
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
widget.setFont(font)
widget.setWordWrapMode(QTextOption.WrapAnywhere)
widget.setFixedWidth(884)
widget.resize(884,740)
widget.setWindowTitle('Paging • type continuously at the top • finish each command with ;')
widget.setPlainText((CARBON/('Import.txt' if '--import' in sys.argv else 'Prompts.txt')).read_text(encoding='utf-8'))
cursor=widget.textCursor()
cursor.setPosition(1)
widget.setTextCursor(cursor)
widget.show()
raise SystemExit(app.exec_())
