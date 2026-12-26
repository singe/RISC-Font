#include "stream.h"
/* Bounded lexical line sort: max eight lines, preserve exact bytes. */
static int less(const u8 *b,u32 x,u32 nx,u32 y,u32 ny){
 u32 i=0;while(i<nx&&i<ny){if(b[x+i]!=b[y+i])return b[x+i]<b[y+i];i++;}return nx<ny;
}
APP_ENTRY int app_main(const struct RiscAPI *a,const char *p){
 int n;const u8 *b=source(a,p,&n);if(!b)return 1;
 u8 off[8],size[8];u32 k=0;
 for(int s=0;s<n;){
  if(k==8)return 2;int end=s;while(end<n&&b[end++]!='\n'){}
  u32 j=k++;while(j&&less(b,s,end-s,off[j-1],size[j-1])){
   off[j]=off[j-1];size[j]=size[j-1];j--;
  }
  off[j]=s;size[j]=end-s;s=end;
 }
 for(u32 i=0;i<k;i++)if(r_write(a,1,b+off[i],size[i])!=size[i])return 1;
 return 0;
}
