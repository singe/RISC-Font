/* Exercise the actual linked minimal C runtime and argc/argv startup. */
#include "../minicrt.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 u32 n;char b[8],c[8];
 if(argc!=3||r_uint(argv[1],&n)||strlen(argv[2])!=4)return 2;
 memset(b,0,sizeof(b));memcpy(b,argv[2],4);
 memset(c,0,sizeof(c));memcpy(c,"test",4);
 if(strcmp(b,c)||memcmp(b,c,8)||r_uint("65536",&n)!=-1)return 3;
 a->puts(b);a->putc('\n');return 0;
}
