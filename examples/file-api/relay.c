#include "../../api.h"

/* Only the leaf is supplied by the caller. Both paths live on the RV32 stack. */
static void path(char *out,const char *prefix,const char *leaf) {
    while (*prefix) *out++=*prefix++;
    while ((*out++=*leaf++)) {}
}
APP_ENTRY int app_main(const struct RiscAPI *api,const char *leaf) {
    char src[16],dst[16],buf[32];
    unsigned len=0,total=0;
    while (leaf[len]) {
        if (len==7 || leaf[len]=='/' || leaf[len]==' ') return 2;
        ++len;
    }
    if (!len) return 2;
    path(src,"/data/",leaf);
    path(dst,"/tmp/",leaf);
    int (*fs)(u32,u32,u32,u32)=api->syscall;
    int in=fs(RS_OPEN,(u32)src,R_O_RDONLY,0);
    if (in<0) return 3;
    int out=fs(RS_OPEN,(u32)dst,R_O_WRONLY|R_O_CREAT|R_O_TRUNC,0);
    if (out<0) {fs(RS_CLOSE,in,0,0);return 4;}
    int n;
    while ((n=fs(RS_READ,in,(u32)buf,sizeof buf))>0) {
        if (fs(RS_WRITE,out,(u32)buf,n)!=n) {n=-1;break;}
        total+=n;
    }
    fs(RS_CLOSE,in,0,0);
    fs(RS_CLOSE,out,0,0);
    if (n<0) return 5;
    api->puts(dst);api->puts(" bytes ");api->putu(total);api->putc('\n');
    return 0;
}
