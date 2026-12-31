#include "../../minicrt.h"

/* The same program runs three times, with distinct markers. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    unsigned char *p = r_workspace(api);
    if (!p) return 2;
    unsigned char marker = *args;
    p[0] = p[R_STAGE_CAPACITY-1] = marker;
    for (;;) {
        int n = r_read(api,R_STDIN,p+4,64);
        if (p[0]!=marker || p[R_STAGE_CAPACITY-1]!=marker) {
            api->puts("shared");
            return 3;
        }
        if (n<=0) return n<0;
        if (r_write(api,R_STDOUT,p+4,n)!=n) return 4;
    }
}
