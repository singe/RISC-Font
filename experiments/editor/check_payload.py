"""Use only through probe_payload.py, with the temporary diagnostic font."""
from qt_test_support import *
w=editor()
for s,want in [('AZ','AZ'),('ZA','ZA'),('8+','8+'),(' Z',' Z'),('x!', 'x!'),('cat nap','x x'),('hot dog','x x'),('something completely new','x x x')]:
    w.clear();w.insertPlainText('$echo '+s+' | wc;')
    assert pixels(w)==[rows(ord(c)) for c in want.ljust(32)],(s,pixels(w)[:5])
    print('cat diagnostic',repr(s),'->',repr(want.upper()))
