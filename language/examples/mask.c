#include "stage.h"

/* Copy input, replacing ASCII digits. Optional argument is a single byte.
 * Unlike cut, this emits each chunk immediately. */
unsigned mask(stream read, stream write, byte **args, byte *buf) {
    unsigned n = 1, i, value, replacement = '#', bad = 0;
    byte *arg = args[0];
    if (arg != 0) {
        replacement = arg[0];
        if (arg[1] != 0) bad = 1;
        if (args[1] != 0) bad = 1;
    }
    while (n != 0) {
        n = read(buf, 64);
        if (bad == 0) {
            i = 0;
            while (i < n) {
                value = buf[i];
                if (value >= '0') {
                    if (value <= '9') buf[i] = replacement;
                }
                i = i + 1;
            }
            if (n != 0) write(buf, n);
        }
    }
    if (bad != 0) return 2;
    return 0;
}
