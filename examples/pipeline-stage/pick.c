#include "../../minicrt.h"

/* Uneven reads, one-byte writes and a nonzero return status. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    unsigned char buf[7];
    int n;
    while ((n = r_read(api, R_STDIN, buf, sizeof buf)) > 0)
        for (int i = 0; i < n; i++)
            if ((buf[i] == args[0] || buf[i] == '\n') &&
                r_write(api, R_STDOUT, &buf[i], 1) != 1) return 1;
    return n < 0 ? 2 : 7;
}
