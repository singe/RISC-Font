#include "../../minicrt.h"

/* Freestanding RV32I program. No scheduler or directory knowledge. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    unsigned char buf[64];
    int n;
    while ((n = r_read(api, R_STDIN, buf, sizeof buf)) > 0) {
        for (int i = 0; i < n; ++i)
            if (buf[i] >= 'A' && buf[i] <= 'Z') buf[i] += 'a' - 'A';
        if (r_write(api, R_STDOUT, buf, n) != n) return 2;
    }
    return n < 0;
}
