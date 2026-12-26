#ifndef RISC_NAMED_STREAM_H
#define RISC_NAMED_STREAM_H
#include "../minicrt.h"
/* Direct-ABI tools avoid argv copying. A file name is at most seven
   characters; no file or "-" selects stdin. Descriptors close on return. */
static inline const u8* source(const struct RiscAPI*a,const char*p,int*n){
 char name[8];u32 i=0;
 while(*p&&*p!=' '){if(i==7)return 0;name[i++]=*p++;}
 while(*p==' ')p++;
 if(*p)return 0;
 name[i]=0;
 u32 addr=i&&!(i==1&&name[0]=='-')?(u32)name:0;
 int ptr=a->syscall(RS_VIEW,addr,(u32)n,0);
 return ptr<0?0:(ptr?(const u8*)ptr:(const u8*)"");
}
#endif
