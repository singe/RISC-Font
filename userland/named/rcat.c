#include "stream.h"
APP_ENTRY int app_main(const struct RiscAPI*a,const char*p){
 int n;const u8*b=source(a,p,&n);
 if(!b)return 1;
 return r_write(a,R_STDOUT,b,n)!=n;
}
