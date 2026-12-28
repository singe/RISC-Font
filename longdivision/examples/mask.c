#include "stage.h"

/* These C11 constructs were outside the old frontend's subset. */
static byte mask_digit(byte c, byte replacement) {
    return c >= '0' && c <= '9' ? replacement : c;
}

unsigned mask(stream read, stream write, byte **args, byte *buf) {
    const byte replacement = args[0] ? args[0][0] : '#';
    const unsigned bad = args[0] && (!replacement || args[0][1] || args[1]);
    unsigned n;
    while ((n = read(buf, 64)) != 0) {
        if (bad) continue;
        for (unsigned i = 0; i < n; ++i)
            buf[i] = mask_digit(buf[i], replacement);
        write(buf, n);
    }
    return bad ? 2 : 0;
}
