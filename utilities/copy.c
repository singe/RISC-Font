/* Binary-safe copy; unlike ROM cp this uses the descriptor ABI. */
#include "../minicrt.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 if(argc!=3)return 2;
 char buf[R_FILE_CAPACITY];
 int f=r_open(a,argv[1],R_O_RDONLY);if(f<0)return 1;
 int n=r_read(a,f,buf,sizeof(buf));r_close(a,f);if(n<0)return 1;
 f=r_open(a,argv[2],R_O_WRONLY|R_O_CREAT|R_O_TRUNC);if(f<0)return 1;
 int count=r_write(a,f,buf,(u32)n);r_close(a,f);return count==n?0:1;
}
