ORDINARY, W, H = 101, 29, 176
N = ORDINARY + 1  # Last slot reserved for roll.
LIMIT = 128
BRIDGE_VERSION, JOURNAL_VERSION = 0x46, 0x47


def slots(body):
    """Count physical journal entries, including a nonempty draft."""
    return sum((len(c)+W-1)//W for c in body.split(';'))


PREFIX,STOP=chr(0xe000),chr(0xe001)
markers=''.join(chr(0xe002+i) for i in range(H))
sheet=PREFIX+STOP+markers
WINDOW=5
BULK=chr(0xe100)
# Each complete command gets a bounded train of fresh continuation glyphs.
EXTRA=175
EDITOR_EXTRA=247
POINTS=32128
BLOCKS=20
BAND,CELLS=6,8
TILES=32//CELLS
