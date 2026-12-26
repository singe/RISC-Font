/* A deliberately small file-size utility using descriptor operations. */
#include "../minicrt.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 if(argc!=2)return 2;
 int fd=r_open(a,argv[1],R_O_RDONLY);if(fd<0)return 1;
 int n=r_size(a,fd);r_close(a,fd);
 if(n<0)return 1;a->putu((u32)n);a->putc('\n');return 0;
}
