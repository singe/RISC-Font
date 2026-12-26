#include "minicrt.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
 if(api->version!=RISC_API_VERSION||api->fs_version!=RISC_FS_VERSION)return 99;
 char input[129];char *argv[9];unsigned n=0;int argc=1;
 argv[0]=(char*)"risc";
 while(n<128&&args[n]){input[n]=args[n];n++;}input[n]=0;
 char *s=input;
 while(*s){
  while(*s==' ')s++;if(!*s)break;
  if(argc==8)return 2;
  argv[argc++]=s;
  while(*s&&*s!=' ')s++;if(*s)*s++=0;
 }
 argv[argc]=0;
 return risc_main(api,argc,argv);
}
