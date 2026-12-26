"""Minimal stock text widget. No input handler or answer generation."""
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont, QFontDatabase
app=QApplication([])
loaded=QFontDatabase.addApplicationFont(str(Path(__file__).with_name('RISC-Font-v1.2.ttf')))
if loaded < 0: raise RuntimeError('Font unavailable')
widget=QPlainTextEdit()
font=QFont("RISC Font Editor 12")
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
widget.setFont(font)
widget.resize(960,420)
widget.show()
raise SystemExit(app.exec_())
