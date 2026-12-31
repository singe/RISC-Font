#include "stream.h"
/* One-byte translation; usage rtr FROM TO [FILE]. Binary-safe stream data. */
APP_ENTRY int app_main(const struct RiscAPI *a,const char *p){
 if(!p[0]||p[1]!=' ')return 2;
 u8 from=*p++;while(*p==' ')p++;
 if(!p[0]||(p[1]&&p[1]!=' '))return 2;
 u8 to=*p++;while(*p==' ')p++;
 int n;const u8 *b=source(a,p,&n);if(!b)return 1;
 u8 out[R_FILE_CAPACITY];
 for(int i=0;i<n;i++){u8 c=b[i];out[i]=c==from?to:c;}
 return r_write(a,R_STDOUT,out,n)!=n;
}
