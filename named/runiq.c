#include "stream.h"
/* Adjacent duplicate lines, exact-byte comparison including the newline. */
APP_ENTRY int app_main(const struct RiscAPI *a,const char *p){
 int n;const u8*b=source(a,p,&n);if(!b)return 1;
 int prev=0,plen=-1;
 for(int start=0;start<n;){
  int end=start;while(end<n&&b[end++]!='\n'){}
  int size=end-start,j=0;
  if(size==plen){while(j<size&&b[prev+j]==b[start+j])j++;}
  if(size!=plen||j!=size){if(r_write(a,1,b+start,size)!=size)return 1;prev=start;plen=size;}
  start=end;
 }
 return 0;
}
