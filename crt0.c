#include "minicrt.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
 if(api->version!=RISC_API_VERSION||api->fs_version!=RISC_FS_VERSION)return 99;
 /* Older kernels return -1; plain invocations return 0. The optional
    v0.9 syscall gives the exact protected guest argument spelling. */
 int encoded=api->syscall(RS_ARGS,0,0,0);
 if(encoded>0)args=(const char*)(u32)encoded;
 char input[129];char *argv[9];unsigned n=0;int argc=1;
 argv[0]=(char*)"risc";
 while(n<128&&args[n]){input[n]=args[n];n++;}input[n]=0;
 char *s=input;
 while(*s){
  while(*s==' ')s++;if(!*s)break;
  if(argc==8)return 2;
  argv[argc++]=s;
  char *d=s;
  while(*s&&*s!=' '){
   u8 c=(u8)*s++;
   if(encoded<=0){*d++=c;continue;}
   if(c!=128)*d++=c&127;
  }
  if(*s)s++;
  *d=0;
 }
 argv[argc]=0;
 return risc_main(api,argc,argv);
}
