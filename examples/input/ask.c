#include "minicrt.h"

/* Read two complete lines, deliberately using short reads. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    unsigned char buf[7];
    (void)args;
    if (r_read(api,R_STDIN,buf,0)!=0) return 4;
    for (int line=0; line<2; ++line) {
        api->puts(line ? "second\n" : "first\n");
        for (;;) {
            int n=r_read(api,R_STDIN,buf,sizeof buf);
            if (n<0) return 1;
            if (!n) { if (r_read(api,R_STDIN,buf,1)!=0) return 5; api->puts("EOF\n"); return 2; }
            if (r_write(api,R_STDOUT,buf,n)!=n) return 3;
            if (buf[n-1]=='\n') break;
        }
    }
    api->puts("done\n");
    return 0;
}
