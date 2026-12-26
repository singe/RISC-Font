/* Original bounded implementation of head [-n N] FILE. */
#include "../minicrt.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 u32 lines=10;
 if(argc==4){if(strcmp(argv[1],"-n")||r_uint(argv[2],&lines)||lines>128)return 2;}
 else if(argc!=2)return 2;
 int fd=r_open(a,argv[argc-1],R_O_RDONLY);if(fd<0)return 1;
 char buf[R_FILE_CAPACITY];int n=r_read(a,fd,buf,sizeof(buf));r_close(a,fd);if(n<0)return 1;
 u32 count=0;while(count<(u32)n&&lines){if(buf[count++]=='\n')lines--;}
 return r_write(a,1,buf,count)==(int)count?0:1;
}
