#include "stream.h"
APP_ENTRY int app_main(const struct RiscAPI*a,const char*p){
 int n;const u8*b=source(a,p,&n);if(!b)return 1;
 u32 l=0,w=0,in=0;
 for(int i=0;i<n;i++){
  u8 c=b[i];if(c=='\n')l++;
  if(c==' '||c=='\n'||c=='\t'||c=='\r')in=0;
  else if(!in){w++;in=1;}
 }
 a->putu(l);a->putc(' ');a->putu(w);a->putc(' ');a->putu(n);a->putc('\n');return 0;
}
