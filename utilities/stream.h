#ifndef RISC_STREAM_H
#define RISC_STREAM_H
#include "../minicrt.h"
/* v0.7 input: no filename or "-" selects guest fd 0. */
static inline int read_source(const struct RiscAPI *a,const char *name,void *dst,u32 cap){
 int fd=R_STDIN;
 if(name&&!(name[0]=='-'&&!name[1])){
  fd=r_open(a,name,R_O_RDONLY);if(fd<0)return -1;
 }
 int n=r_read(a,fd,dst,cap);if(fd>=3)r_close(a,fd);return n;
}
#endif
