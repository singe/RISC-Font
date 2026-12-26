# v1.6 research probe | Automatic bank selection

This deliberately reproduces incorrect cached output. Use only in an isolated test session. No system-wide install. On Linux with Qt5, system Python 3 with PyQt5, Fontconfig and full FreeType hinting, run from this folder

    sh with-font /usr/bin/python3 inplace.py
    sh with-font /usr/bin/python3 try_qt.py

The first drives one widget, reads pixels, and prints first and last glyph IDs from a separate unhinted layout. The second opens a stock widget. Type $echo abc def | grep bc; and change bc to bd, then back to bc, then to bj. The last case deliberately collides. See results.txt. Do not trust the results as a working shell. All commands keep the $ prefix. Manual editing that temporarily produces other valid commands can consume additional banks.

To rebuild with Python and fontTools run python3 build.py. The supplied font was renamed after the first build to isolate the family from Twilight. The generator uses that distinct name directly. The base font and two support modules come from the v1.4 checkpoint. The interpreter, launch routine and ROM are inherited. GSUB computes a rolling state starting at zero over the text, literal pipe separator including spaces and grep, and search pattern, excluding the final semicolon. Each byte updates state to (3 * state + ASCII) modulo 7. The resulting state selects separate IDs for all writers, the delimiter and the reader. Different states still use the same underlying twilight points. There is no cache invalidation. Reusing a bank for new content can yield stale, blank or mixed results. This probe is archived separately from the v1.6 build.
