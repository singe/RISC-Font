/* Original binary-safe single-input cat. */
#include "stream.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 if(argc>2)return 2;
 u8 buf[R_FILE_CAPACITY];int n=read_source(a,argc==2?argv[1]:0,buf,sizeof(buf));
 if(n<0)return 1;return r_write(a,R_STDOUT,buf,(u32)n)==n?0:1;
}
