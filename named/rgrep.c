#include "stream.h"
APP_ENTRY int app_main(const struct RiscAPI*a,const char*p){
 const char*pat=p;
 while(*p&&*p!=' ')p++;
 unsigned len=p-pat;if(!len)return 2;
 while(*p==' ')p++;
 int n;const u8*b=source(a,p,&n);if(!b)return 2;
 int matched=0;
 for(int start=0;start<n;){
  int end=start;while(end<n&&b[end]!='\n')end++;
  int next=end+(end<n);
  for(int j=start;j+len<=(unsigned)end;j++){
   unsigned k=0;while(k<len&&b[j+k]==(u8)pat[k])k++;
   if(k==len){if(r_write(a,R_STDOUT,b+start,next-start)!=next-start)return 2;matched=1;break;}
  }
  start=next;
 }
 return matched?0:1;
}
