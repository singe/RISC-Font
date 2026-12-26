# Twilight point experiment for RISC Font v1.4

The included TTF is a modified research copy. Keep it isolated from the original. Its family and filename are unchanged for the Qt tests. Never overwrite the original. Use a disposable Linux session with full native TrueType hinting, Qt5 and python3-pyqt5. For manual testing run inside this directory on a graphical desktop.

    ./with-font /usr/bin/python3 try_qt.py

In a fresh process type $echo abcdef | grep bc; and then on another line #echo banana | grep an; . Try $echo acbdef | grep bc; in a new process. Only six ASCII alphanumeric characters in the first argument and two in the second are supported. One use per prefix per process. A blank is ambiguous on an unsupported platform. Always try a positive control.

To reproduce the automated offscreen test, unpack this directory inside a v1.4 source checkout, leaving the editor directory intact. From the checkout root run the following. The first command requires Python with fontTools and rebuilds only the probe copy.

    PYTHONPATH=. python3 twilight-probe/probe.py
    export PYTHONPATH="$PWD:$PWD/editor"
    cd twilight-probe
    ./with-font /usr/bin/python3 read.py '$echo abcdef | grep bc;' '#echo ghijkl | grep hi;' '$echo acbdef | grep bc;'
    ./with-font /usr/bin/python3 read.py '$echo acbdef | grep bc;' '#echo banana | grep an;'
    ./with-font /usr/bin/python3 read.py '$echo ABCdef | grep bc;' '#echo ABCdef | grep BC;'

The third line of results.txt is a deliberate stale-output demonstration. The fourth line shows the same query in a fresh process. read.py drives Qt and decodes pixels only. No guest RAM trace was collected. The semicolon glyph calls v1.4 function 48 once per execution of its hint program. A renderer can hint multiple times or skip hinting. The other glyphs only write position-specific ASCII values into twilight points. The prefix selects separate glyph IDs for all writers and the final reader. No match logic in GSUB. No guarantee that other renderers retain points or process glyphs in the same order.
