#include "stage.h"

/* One field per line. Options -d X, -f N, -s (attached forms also work).
 * A whole 1524-byte file fits in scratch. Drain before validating arguments
 * so that even invalid downstream invocations let the producers finish. */
unsigned cut(stream read, stream write, byte **args, byte *buf) {
    unsigned size = 0, n = 1, delim = 9, field = 0, skip = 0;
    unsigned k = 0, flag, c, j, i = 0, out = 0;
    unsigned start, stop, count;
    byte *arg;
    while (n != 0) {
        n = read(buf + size, 64);
        size = size + n;
        if (size > 1600) return 2;
    }
    while (args[k] != 0) {
        arg = args[k];
        k = k + 1;
        if (arg[0] != '-') return 2;
        flag = arg[1];
        if (flag == 0) return 2;
        j = 2;
        if (flag == 's') {
            if (arg[j] != 0) return 2;
            skip = 1;
        } else {
            if (arg[j] == 0) {
                arg = args[k];
                if (arg == 0) return 2;
                k = k + 1;
                j = 0;
            }
            if (flag == 'd') {
                delim = arg[j];
                if (arg[j + 1] != 0) return 2;
            } else {
                if (flag != 'f') return 2;
                if (field != 0) return 2;
                while (arg[j] != 0) {
                    c = arg[j];
                    if (c < '0') return 2;
                    if (c > '9') return 2;
                    field = (field << 3) + (field << 1) + c - '0';
                    if (field > 1525) return 2;
                    j = j + 1;
                }
                if (field == 0) return 2;
            }
        }
    }
    if (field == 0) return 2;
    if (size == 0) return 0;
    if (buf[size - 1] != '\n') {
        buf[size] = '\n';
        size = size + 1;
    }
    while (i < size) {
        start = i;
        stop = i;
        count = 1;
        while (buf[i] != '\n') {
            if (buf[i] == delim) {
                if (count == field) stop = i;
                count = count + 1;
                if (count == field) start = i + 1;
            }
            i = i + 1;
        }
        if (count == field) stop = i;
        if (count == 1) stop = i;
        if (((count != 1) | (skip == 0)) != 0) {
            while (start < stop) {
                buf[out] = buf[start];
                start = start + 1;
                out = out + 1;
            }
            buf[out] = '\n';
            out = out + 1;
        }
        i = i + 1;
    }
    if (out != 0) write(buf, out);
    return 0;
}
