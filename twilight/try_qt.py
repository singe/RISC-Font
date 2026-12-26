"""Minimal stock text widget. No input handler or answer generation."""
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QPlainTextEdit
from PyQt5.QtGui import QFont, QFontDatabase
app=QApplication([])
loaded=QFontDatabase.addApplicationFont(str(Path(__file__).with_name('RISC-Font-v1.5-Twilight.ttf')))
if loaded < 0: raise RuntimeError('Font unavailable')
widget=QPlainTextEdit()
font=QFont("RISC Font Twilight")
font.setPixelSize(40)
font.setHintingPreference(QFont.PreferFullHinting)
widget.setFont(font)
widget.resize(1400,420)
widget.show()
raise SystemExit(app.exec_())
