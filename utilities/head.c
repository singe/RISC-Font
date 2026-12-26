/* Original bounded implementation of head [-n N] FILE. */
#include "stream.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 u32 lines=10;
 int i=1;
 if(argc>=2&&!strcmp(argv[1],"-n")){if(argc<3||r_uint(argv[2],&lines)||lines>128)return 2;i=3;}
 if(argc>i+1)return 2;
 char buf[R_FILE_CAPACITY];int n=read_source(a,argc==i+1?argv[i]:0,buf,sizeof(buf));if(n<0)return 1;
 u32 count=0;while(count<(u32)n&&lines){if(buf[count++]=='\n')lines--;}
 return r_write(a,1,buf,count)==(int)count?0:1;
}
