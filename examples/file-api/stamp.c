#include "../../minicrt.h"

/* The caller chooses the path. No paths are embedded in this image. */
APP_ENTRY int app_main(const struct RiscAPI *api,const char *path) {
    int fd=r_open(api,path,R_O_WRONLY|R_O_CREAT|R_O_TRUNC);
    if (fd<0) return 1;
    int n=r_write(api,fd,"stamped\n",8);
    r_close(api,fd);
    if (n!=8) return 2;
    api->puts("Saved\n");
    return 0;
}
