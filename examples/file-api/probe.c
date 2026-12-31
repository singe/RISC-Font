#include "../../api.h"

/* Run in /tmp. Exercise helpers, descriptor state and an embedded NUL. */
APP_ENTRY int app_main(const struct RiscAPI *a,const char *arg) {
    int (*f)(u32,u32,u32,u32)=a->syscall;
    char b[16];
    u32 n=0;
    if (a->write_file("../data/./note","written") ||
        a->read_file("/data/note",b,sizeof b)!=7 || b[0]!='w') return 1;
    if (a->write_file("/absent/file","bad")!=-1 ||
        a->write_file("/tmp","bad")!=-1 ||
        a->write_file("/data/overlong","bad")!=-1) return 2;
    u32 path=(u32)"./blob";
    int fd=f(RS_OPEN,path,R_O_RDWR|R_O_CREAT|R_O_TRUNC,0);
    if(fd<3 || f(RS_WRITE,fd,(u32)"A\0B",3)!=3 || f(RS_SIZE,fd,0,0)!=3) return 3;
    if(f(RS_SEEK,fd,0,R_SEEK_SET) || f(RS_READ,fd,(u32)b,3)!=3 ||
       b[0]!='A' || b[1] || b[2]!='B') return 4;
    if(f(RS_UNLINK,path,0,0)!=-1 || f(RS_CLOSE,fd,0,0)) return 5;
    int v=f(RS_VIEW,(u32)"/tmp/blob",(u32)&n,0);
    if(v<0 || n!=3 || ((char*)v)[2]!='B') return 6;
    if(f(RS_UNLINK,path,0,0) || f(RS_OPEN,path,0,0)!=-1 ||
       a->write_file("new","reused")) return 7;
    a->puts("ABI OK\n");
    return 0;
}
