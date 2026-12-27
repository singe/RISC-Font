N,W,H=100,30,176
PREFIX,STOP=chr(0xe000),chr(0xe001)
markers=''.join(chr(0xe002+i) for i in range(H))
sheet=PREFIX+STOP+markers
WINDOW=5
BULK=chr(0xe100)
# Each complete command gets a bounded train of fresh continuation glyphs.
EXTRA=17
POINTS=32128
BLOCKS=24
